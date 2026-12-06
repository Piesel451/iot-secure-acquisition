import json
import os
import random
import time
from datetime import datetime, timezone

from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

BOOTSTRAP_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
TOPIC = os.getenv("KAFKA_TOPIC", "sim.sensors")
SENSOR_ID = os.getenv("SENSOR_ID", "sensor-01")
INTERVAL = float(os.getenv("INTERVAL_SECONDS", "2"))


def create_producer() -> KafkaProducer:
    while True:
        try:
            return KafkaProducer(
                bootstrap_servers=BOOTSTRAP_SERVERS,
                value_serializer=lambda data: json.dumps(data).encode("utf-8"),
            )
        except NoBrokersAvailable:
            print(f"Waiting for broker at {BOOTSTRAP_SERVERS}...", flush=True)
            time.sleep(2)


def main() -> None:
    producer = create_producer()
    seq = 0
    print(f"Generator started. Publishing to topic '{TOPIC}' every {INTERVAL}s.", flush=True)

    try:
        while True:
            seq += 1
            payload = {
                "sensorId": SENSOR_ID,
                "seq": seq,
                "temperature": round(random.uniform(20.0, 28.0), 2),
                "humidity": round(random.uniform(40.0, 65.0), 2),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
            producer.send(TOPIC, value=payload)
            producer.flush()
            print(f"Sent: {payload}", flush=True)
            time.sleep(INTERVAL)
    finally:
        producer.close()


if __name__ == "__main__":
    main()
