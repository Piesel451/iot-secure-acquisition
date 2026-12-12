import json
import os
import time

import httpx
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "sim.sensors")
API_URL = "https://rest-api:8443/api/measurements"


def create_consumer() -> KafkaConsumer:
    while True:
        try:
            return KafkaConsumer(
                KAFKA_TOPIC,
                bootstrap_servers=KAFKA_SERVERS,
                group_id="rest-client-group",
                auto_offset_reset="latest",
                value_deserializer=lambda data: json.loads(data.decode("utf-8")),
            )
        except NoBrokersAvailable:
            print(f"Waiting for Redpanda at {KAFKA_SERVERS}...", flush=True)
            time.sleep(2)


def main() -> None:
    consumer = create_consumer()

    # TODO later add Authorization header with JWT
    headers = {
        "Content-Type": "application/json",
    }

    with httpx.Client(verify="/certs/ca.crt", headers=headers, timeout=10.0) as client:
        try:
            for message in consumer:
                data = message.value

                try:
                    response = client.post(API_URL, json=data)

                    print(f"Sent seq={data.get('seq')}, Status: {response.status_code}, Response: {response.text}", flush=True)                
                except httpx.RequestError as e:
                    print(f"Network error while sending seq={data.get('seq')}: {e}", flush=True)

        finally:
            consumer.close()


if __name__ == "__main__":
    main()