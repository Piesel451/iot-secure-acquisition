import json
import os
import ssl
import time

import paho.mqtt.client as mqtt
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "sim.sensors")

MQTT_HOST = os.getenv("MQTT_HOST", "mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "8883"))
MQTT_TOPIC = os.getenv("MQTT_TOPIC", "iot/sensors/telemetry")
MQTT_USER = os.getenv("MQTT_USER", "mqtt-publisher")
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "")

CA_CERT = os.getenv("CA_CERT", "/certs/ca.crt")

CLIENT_CERT = os.getenv("CLIENT_CERT", "/certs/client.crt")
CLIENT_KEY = os.getenv("CLIENT_KEY", "/certs/client.key")


def create_consumer() -> KafkaConsumer:
    while True:
        try:
            return KafkaConsumer(
                KAFKA_TOPIC,
                bootstrap_servers=KAFKA_SERVERS,
                group_id="mqtt-publisher-group",
                auto_offset_reset="latest",
                value_deserializer=lambda data: json.loads(data.decode("utf-8")),
            )
        except NoBrokersAvailable:
            print(f"Waiting for Redpanda at {KAFKA_SERVERS}...", flush=True)
            time.sleep(2)


def create_mqtt_client() -> mqtt.Client:
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="iot-mqtt-publisher")
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.tls_set(ca_certs=CA_CERT, certfile=CLIENT_CERT, keyfile=CLIENT_KEY, tls_version=ssl.PROTOCOL_TLS_CLIENT) #TLS 1.3 domyślnie
    client.tls_insecure_set(False)

    while True:
        try:
            client.connect(MQTT_HOST, MQTT_PORT, keepalive=60)
            client.loop_start() #obłsuga mqtt na oddzielnym wątku
            print(f"Connected to Mosquitto at {MQTT_HOST}:{MQTT_PORT} as '{MQTT_USER}'.", flush=True)
            return client
        except OSError as exc:
            print(f"Waiting for Mosquitto ({exc})...", flush=True)
            time.sleep(2)


def main() -> None:
    mqtt_client = create_mqtt_client()
    consumer = create_consumer()
    print(f"Forwarding '{KAFKA_TOPIC}' -> MQTT '{MQTT_TOPIC}'.", flush=True)

    try:
        for message in consumer:
            payload = json.dumps(message.value)
            info = mqtt_client.publish(MQTT_TOPIC, payload, qos=1)
            info.wait_for_publish()
            print(f"Published seq={message.value.get('seq')} to {MQTT_TOPIC}", flush=True)
    finally:
        consumer.close()
        mqtt_client.loop_stop()
        mqtt_client.disconnect()


if __name__ == "__main__":
    main()
