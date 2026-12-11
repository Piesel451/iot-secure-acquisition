import json
import os
import ssl
import time
from datetime import datetime, timezone

import paho.mqtt.client as mqtt
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
KAFKA_OUTPUT_TOPIC = os.getenv("KAFKA_OUTPUT_TOPIC", "iot.ingested")

MQTT_HOST = os.getenv("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "iot/sensors/telemetry")
MQTT_USER = os.getenv("MQTT_USER", "mqtt-collector")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")

CA_CERT = os.getenv("CA_CERT", "/certs/ca.crt")

CLIENT_CERT = os.getenv("CLIENT_CERT", "/certs/client.crt")
CLIENT_KEY = os.getenv("CLIENT_KEY", "/certs/client.key")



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

    def on_connect(client, userdata, flags, reason_code, properties):
        if reason_code == 0:
            print(f"Connected to Mosquitto as '{MQTT_USER}'. Subscribing to '{MQTT_TOPIC}'.", flush=True)
            client.subscribe(MQTT_TOPIC, qos=1)
        else:
            print(f"MQTT connection refused: {reason_code}", flush=True)

    def on_message(client, userdata, msg):
        received_dt = datetime.now(timezone.utc)
        data = json.loads(msg.payload.decode("utf-8"))

        latency_ms = None
        if "timestamp" in data:
            sent_dt = datetime.fromisoformat(data["timestamp"])
            latency_ms = round((received_dt - sent_dt).total_seconds() * 1000, 2)

        ingested = {
            "protocol": "mqtt",
            **data,
            "receivedAt": received_dt.isoformat(),
            "latencyMs": latency_ms,
        }
        producer.send(KAFKA_OUTPUT_TOPIC, value=ingested)
        producer.flush()
        print(f"Ingested seq={data.get('seq')} latency={latency_ms}ms -> {KAFKA_OUTPUT_TOPIC}", flush=True)

    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="iot-mqtt-collector")
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.tls_set(ca_certs=CA_CERT, certfile=CLIENT_CERT, keyfile=CLIENT_KEY, tls_version=ssl.PROTOCOL_TLS_CLIENT) #TLS 1.3 domyślnie
    client.tls_insecure_set(False)
    client.on_connect = on_connect
    client.on_message = on_message

    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            break
        except OSError as exc:
            print(f"Waiting for Mosquitto ({exc})...", flush=True)
            time.sleep(2)

    try:
        client.loop_forever()
    finally:
        client.disconnect()
        producer.close()


if __name__ == "__main__":
    main()
