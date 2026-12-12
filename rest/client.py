import json
import os
import time

import httpx
from kafka import KafkaConsumer
from kafka.errors import NoBrokersAvailable

KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
KAFKA_TOPIC = os.getenv("KAFKA_TOPIC", "sim.sensors")
API_MEASURMENTS_URL = os.getenv("API_MEASURMENTS_URL", "https://rest-api:8443/api/measurements")
API_TOKEN_URL = os.getenv("API_TOKEN_URL", "https://rest-api:8443/api/token")

REST_API_KEY = os.environ["REST_API_KEY"]

def fetch_token(client: httpx.Client) -> str:
    while True:
        try:
            response = client.post(API_TOKEN_URL, headers={"X-API-Key": REST_API_KEY})
            response.raise_for_status()
            return response.json()["access_token"]
        except (httpx.RequestError, httpx.HTTPStatusError) as e:
            print(f"Waiting for auth token from {API_TOKEN_URL}: {e}", flush=True)
            time.sleep(2)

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

    with httpx.Client(verify="/certs/ca.crt", timeout=10.0) as client:
        token = fetch_token(client)
        headers = {"Authorization": f"Bearer {token}"}
        try:
            for message in consumer:
                data = message.value

                try:
                    response = client.post(API_MEASURMENTS_URL, json=data, headers=headers)

                    if response.status_code == 401:
                        print("Token expired, fetching new...", flush=True)
                        token = fetch_token(client)
                        headers = {"Authorization": f"Bearer {token}"}
                        response = client.post(API_MEASURMENTS_URL, json=data, headers=headers)

                    print(f"Sent seq={data.get('seq')}, Status: {response.status_code}, Response: {response.text}", flush=True)                
                except httpx.RequestError as e:
                    print(f"Network error while sending seq={data.get('seq')}: {e}", flush=True)

        finally:
            consumer.close()


if __name__ == "__main__":
    main()