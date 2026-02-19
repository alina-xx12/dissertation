from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI()

class Reading(BaseModel):
    patient_id: int
    heart_rate: int
    temperature: float

@app.get("/")
def read_root():
    return {"message": "Medical monitoring API is running"}

@app.post("/readings")
def receive_reading(reading: Reading):
    return {
        "status": "received",
        "data": reading
    }
