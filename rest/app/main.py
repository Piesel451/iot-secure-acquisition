import json
import time
from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import hmac
import os

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from pydantic import BaseModel, ConfigDict, Field

KAFKA_SERVERS = os.getenv("KAFKA_BOOTSTRAP_SERVERS", "redpanda:9092")
KAFKA_OUTPUT_TOPIC = os.getenv("KAFKA_OUTPUT_TOPIC", "iot.ingested")

JWT_SECRET = os.environ["JWT_SECRET"]
REST_API_KEY = os.environ["REST_API_KEY"]
JWT_ALGORITHM = "HS256"
JWT_SUBJ = "rest-client"
JWT_ISSUER = "iot-rest-api"
JWT_AUDIENCE = "iot-measurements"
JWT_EXPIRE_MINUTES = 5

INSECURE = os.getenv("INSECURE", "false").lower() == "true"

bearer_scheme = HTTPBearer()
app = FastAPI()

class Measurement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sensorId: str = Field(..., pattern=r"^sensor-[0-9]{2}$")
    seq: int = Field(..., ge=0, le=2_147_483_647, strict=True)
    temperature: Decimal = Field(..., ge=-999999, le=999999, decimal_places=2, allow_inf_nan=False)
    humidity: Decimal = Field(..., ge=-999999, le=999999, decimal_places=2, allow_inf_nan=False)
    timestamp: datetime

def _create_producer() -> KafkaProducer:
    while True:
        try:
            return KafkaProducer(
                bootstrap_servers=KAFKA_SERVERS,
                value_serializer=lambda data: json.dumps(data).encode("utf-8"),
            )
        except NoBrokersAvailable:
            print(f"Waiting for Redpanda at {KAFKA_SERVERS}...", flush=True)
            time.sleep(2)

producer = _create_producer()

def verify_jwt(auth: HTTPAuthorizationCredentials = Depends(bearer_scheme)) -> dict:
    token = auth.credentials
    try:
        return jwt.decode(
            token,
            JWT_SECRET,
            algorithms=[JWT_ALGORITHM],
            audience=JWT_AUDIENCE,
            issuer=JWT_ISSUER,
            options={"require": ["exp", "sub", "iss", "aud"]},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token")

@app.post("/api/token", status_code=status.HTTP_200_OK)
def create_jwt_token(x_api_key: str = Header(..., alias="X-API-Key")):
    if not INSECURE and not hmac.compare_digest(x_api_key, REST_API_KEY):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )

    now = datetime.now(timezone.utc)
    payload = {
        "sub": JWT_SUBJ,
        "iss": JWT_ISSUER,
        "aud": JWT_AUDIENCE,
        "iat": now,
        "exp": now + timedelta(minutes=JWT_EXPIRE_MINUTES),
    }

    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return {"access_token": token, "token_type": "bearer"}

@app.post("/api/measurements", status_code=status.HTTP_202_ACCEPTED)
def post_measurements(measurement: Measurement, token_data: dict = Depends(verify_jwt)):

   
    received_dt = datetime.now(timezone.utc)

    ingested = {
        "protocol": "rest",
        "temperature": float(measurement.temperature),
        "humidity": float(measurement.humidity),
        "receivedAt": received_dt.isoformat(),
    }

    producer.send(KAFKA_OUTPUT_TOPIC, value=ingested)
    producer.flush()
    print(f"Collected: {ingested}. Send to -> {KAFKA_OUTPUT_TOPIC}", flush=True)

    return {"status": "accepted", "sensorId": measurement.sensorId, "seq": measurement.seq}