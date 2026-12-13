import asyncio
import json
import os
import ssl
import threading
import time

from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable
from pymodbus.server import ModbusTlsServer
from pymodbus.simulator import DataType, SimData, SimDevice


KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "sim.sensors")

MODBUS_LISTEN_HOST = os.getenv("MODBUS_LISTEN_HOST", "0.0.0.0") 
MODBUS_PORT = int(os.getenv("MODBUS_PORT", "802"))

CA_CERT = os.getenv("CA_CERT", "/certs/ca.crt")

SERVER_CERT = os.getenv("SERVER_CERT", "/certs/server.crt")
SERVER_KEY = os.getenv("SERVER_KEY", "/certs/server.key")

INSECURE = os.getenv("INSECURE", "false").lower() == "true"


def create_consumer() -> KafkaConsumer:
    while True:
        try:
            return KafkaConsumer(
                KAFKA_TOPIC,
                bootstrap_servers=KAFKA_SERVERS,
                group_id="modbus-server-group",
                auto_offset_reset="latest",
                value_deserializer=lambda data: json.loads(data.decode("utf-8")),
            )
        except NoBrokersAvailable:
            print(f"Waiting for Redpanda at {KAFKA_SERVERS}...", flush=True)
            time.sleep(2)

def kafka_to_registers_loop(server: ModbusTlsServer, loop: asyncio.AbstractEventLoop) -> None:
    consumer = create_consumer()
    try:
        for message in consumer:
            data = message.value

            temp_reg = max(0, int(round(float(data.get("temperature", 0.0)) * 100)))
            hum_reg = max(0, int(round(float(data.get("humidity", 0.0)) * 100)))

            future = asyncio.run_coroutine_threadsafe(
                server.async_setValues(
                    device_id=1,
                    func_code=3,
                    address=0,
                    values=[temp_reg, hum_reg],
                ), loop)
            future.result() 

            print(f"Saved seq={data.get('seq')} -> state of registers={[temp_reg, hum_reg]}",flush=True,)
    finally:
        consumer.close()


async def main() -> None:
    sim_data = SimData(
        address=0,
        values=[0, 0],
        datatype=DataType.REGISTERS,
    )

    device = SimDevice(id=1, simdata=[sim_data])

    tls_context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls_context.minimum_version = ssl.TLSVersion.TLSv1_3
    tls_context.verify_mode = ssl.CERT_NONE if INSECURE else ssl.CERT_REQUIRED
    if not INSECURE:
        tls_context.load_verify_locations(cafile=CA_CERT)
    tls_context.load_cert_chain(certfile=SERVER_CERT, keyfile=SERVER_KEY)

    server = ModbusTlsServer(
        context=device,
        address=(MODBUS_LISTEN_HOST, MODBUS_PORT),
        sslctx=tls_context,
    )

    loop = asyncio.get_running_loop()

    #konsument kafki na osobnym wątku żeby nie blokował serwera
    threading.Thread(
            target=kafka_to_registers_loop,
            args=(server, loop),
            daemon=True,
        ).start()

    print(f"Starting Modbus server on {MODBUS_LISTEN_HOST}:{MODBUS_PORT}...", flush=True)

    await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main())
