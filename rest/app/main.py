from fastapi import FastAPI, HTTPException, status

from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field

app = FastAPI()

class Measurement(BaseModel):
    model_config = ConfigDict(extra="forbid")

    sensorId: str = Field(..., pattern=r"^sensor-[0-9]{2}$")
    seq: int = Field(..., ge=0, le=2_147_483_647, strict=True)
    temperature: Decimal = Field(..., ge=-999999, le=999999, decimal_places=2, allow_inf_nan=False)
    humidity: Decimal = Field(..., ge=-999999, le=999999, decimal_places=2, allow_inf_nan=False)
    timestamp: datetime


@app.get("/")
def read_root():
    return {"Hello": "World"}


@app.post("/api/measurements", status_code=status.HTTP_202_ACCEPTED)
def post_measurements(measurement: Measurement):
    print(f"Collected: {measurement.sensorId} | seq={measurement.seq}", flush=True)
    #TODO send further to kafka via KafkaService or some built in lirbary ?

    return {"status": "accepted", "sensorId": measurement.sensorId, "seq": measurement.seq}