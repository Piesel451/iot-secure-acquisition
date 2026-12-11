import json
import os
import ssl
import time
from datetime import datetime, timezone

from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable
from pymodbus.client import ModbusTlsClient
from pymodbus.exceptions import ModbusException

KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
KAFKA_OUTPUT_TOPIC = os.getenv("KAFKA_OUTPUT_TOPIC", "iot.ingested")

MODBUS_SERVER_HOST = os.getenv("MODBUS_SERVER_HOST", "modbus-server")
MODBUS_PORT = int(os.getenv("MODBUS_PORT", "802"))

CA_CERT = os.getenv("CA_CERT", "/certs/ca.crt")

CLIENT_CERT = os.getenv("CLIENT_CERT", "/certs/client.crt")
CLIENT_KEY = os.getenv("CLIENT_KEY", "/certs/client.key")


class ModbusSSLContext(ssl.SSLContext):
    def wrap_socket(self, sock, server_side=False, **kwargs):
        if not server_side:
            kwargs["server_hostname"] = MODBUS_SERVER_HOST

        return super().wrap_socket(
            sock,
            server_side=server_side,
            **kwargs
        )

def create_producer() -> KafkaProducer:
    while True:
        try:
            return KafkaProducer(
                bootstrap_servers=KAFKA_SERVERS,
                value_serializer=lambda data: json.dumps(data).encode("utf-8"),
            )
        except NoBrokersAvailable:
            print(f"Waiting for Redpanda at {KAFKA_SERVERS}...", flush=True)
            time.sleep(2)


def main() -> None:
    producer = create_producer()

    tls_context = ModbusSSLContext(ssl.PROTOCOL_TLS_CLIENT)
    tls_context.load_verify_locations(cafile=CA_CERT)
    tls_context.minimum_version = ssl.TLSVersion.TLSv1_3
    tls_context.load_cert_chain(certfile=CLIENT_CERT, keyfile=CLIENT_KEY)

    client = ModbusTlsClient(
        host=MODBUS_SERVER_HOST,
        port=MODBUS_PORT,
        sslctx=tls_context
    )

    try:
        while not client.connect():
            print("Connect to the Modbus server failed.", flush=True)
            time.sleep(2)

        print("Connected to Modbus server.", flush=True)

        while True:
            try:
                response = client.read_holding_registers(
                    address=0,
                    count=2,
                    device_id=1
                )
            except ModbusException as exc:
                print(f"Modbus connection error ({exc}), retrying...", flush=True)
                client.close()
                time.sleep(2)
                client.connect()
                continue

            received_dt = datetime.now(timezone.utc)

            if response.isError():
                print(f"Modbus error: {response}", flush=True)
            else:
                temp_raw, hum_raw = response.registers
                ingested = {
                    "protocol": "modbus",
                    "temperature": round(temp_raw / 100.0, 2),
                    "humidity": round(hum_raw / 100.0, 2),
                    "receivedAt": received_dt.isoformat(),
                }
                producer.send(KAFKA_OUTPUT_TOPIC, value=ingested)
                producer.flush()
                print(f"Ingested {ingested} -> {KAFKA_OUTPUT_TOPIC}", flush=True)

            time.sleep(2)

    finally:
        client.close()
        producer.close()

if __name__ == "__main__":
    main()