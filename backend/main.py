from datetime import datetime, timedelta, timezone

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import desc

from .db import Base, engine, SessionLocal
from .models import Reading, Alert
from .schemas import ReadingCreate, ReadingOut, AlertOut

app = FastAPI(title="Medical Monitoring API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Base.metadata.create_all(bind=engine)

# --- Thresholds (v1) ---
HR_LOW, HR_HIGH = 60, 100
TEMP_LOW, TEMP_HIGH = 36.1, 37.8

DUPLICATE_WINDOW_MINUTES = 10  # prevent duplicates within this time window


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def determine_alerts(payload: ReadingCreate) -> list[tuple[str, str]]:
    """Return list of (alert_type, message) for out-of-range conditions."""
    alerts: list[tuple[str, str]] = []

    if payload.heart_rate < HR_LOW:
        alerts.append(("HEART_RATE_LOW", f"Heart rate low: {payload.heart_rate} bpm"))
    elif payload.heart_rate > HR_HIGH:
        alerts.append(("HEART_RATE_HIGH", f"Heart rate high: {payload.heart_rate} bpm"))

    if payload.temperature < TEMP_LOW:
        alerts.append(("TEMP_LOW", f"Temperature low: {payload.temperature} °C"))
    elif payload.temperature > TEMP_HIGH:
        alerts.append(("TEMP_HIGH", f"Temperature high: {payload.temperature} °C"))

    return alerts


def recently_created_same_alert(db: Session, patient_id: int, alert_type: str) -> bool:
    cutoff = datetime.now(timezone.utc) - timedelta(minutes=DUPLICATE_WINDOW_MINUTES)

    existing = (
        db.query(Alert)
        .filter(
            Alert.patient_id == patient_id,
            Alert.alert_type == alert_type,
            Alert.is_active == True,  # only consider active
            Alert.created_at >= cutoff
        )
        .first()
    )
    return existing is not None


def resolve_alert_if_back_to_normal(db: Session, patient_id: int, alert_type: str):
    """If condition is normal now, resolve any active alerts of that type."""
    active_alerts = (
        db.query(Alert)
        .filter(
            Alert.patient_id == patient_id,
            Alert.alert_type == alert_type,
            Alert.is_active == True,
        )
        .all()
    )
    if not active_alerts:
        return

    now = datetime.now(timezone.utc)
    for a in active_alerts:
        a.is_active = False
        a.resolved_at = now


@app.get("/")
def root():
    return {"message": "API running"}


@app.post("/readings", response_model=ReadingOut)
def create_reading(payload: ReadingCreate, db: Session = Depends(get_db)):
    # 1) Store reading
    reading = Reading(**payload.model_dump())
    db.add(reading)
    db.commit()
    db.refresh(reading)

    # 2) Determine which alerts should be triggered
    triggered = determine_alerts(payload)

    # 3) Resolve alerts if back to normal (optional but realistic)
    # If HR is normal, resolve HR alerts; same for TEMP.
    if HR_LOW <= payload.heart_rate <= HR_HIGH:
        resolve_alert_if_back_to_normal(db, payload.patient_id, "HEART_RATE_LOW")
        resolve_alert_if_back_to_normal(db, payload.patient_id, "HEART_RATE_HIGH")

    if TEMP_LOW <= payload.temperature <= TEMP_HIGH:
        resolve_alert_if_back_to_normal(db, payload.patient_id, "TEMP_LOW")
        resolve_alert_if_back_to_normal(db, payload.patient_id, "TEMP_HIGH")

    # 4) Create alerts if needed, preventing duplicates in time window
    for alert_type, message in triggered:
        if not recently_created_same_alert(db, payload.patient_id, alert_type):
            db.add(Alert(
                patient_id=payload.patient_id,
                alert_type=alert_type,
                message=message,
                is_active=True
            ))

    db.commit()
    return reading


@app.get("/alerts", response_model=list[AlertOut])
def list_alerts(db: Session = Depends(get_db), limit: int = 50, active_only: bool = False):
    q = db.query(Alert)
    if active_only:
        q = q.filter(Alert.is_active == True)

    return q.order_by(desc(Alert.id)).limit(limit).all()


@app.get("/patients/{patient_id}/alerts", response_model=list[AlertOut])
def list_alerts_for_patient(patient_id: int, db: Session = Depends(get_db), active_only: bool = False):
    q = db.query(Alert).filter(Alert.patient_id == patient_id)
    if active_only:
        q = q.filter(Alert.is_active == True)
    return q.order_by(desc(Alert.id)).all()

class LoginIn(BaseModel):
    username: str
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

@app.post("/login", response_model=TokenOut)
def login(payload: LoginIn):
    # TODO later: check DB + hashed password
    if payload.username == "admin" and payload.password == "admin123":
        return {"access_token": "demo-token"}
    raise HTTPException(status_code=401, detail="Invalid credentials")

@app.get("/patients")
def list_patients(db: Session = Depends(get_db)):
    # patients = any patient_id we've seen readings for
    patient_ids = db.query(Reading.patient_id).distinct().order_by(Reading.patient_id).all()
    return {"patients": [pid for (pid,) in patient_ids]}

@app.get("/patients/latest-readings")
def latest_readings(db: Session = Depends(get_db)):
    # Simple approach: fetch latest N readings and pick latest per patient in Python
    rows = db.query(Reading).order_by(Reading.id.desc()).limit(500).all()
    latest = {}
    for r in rows:
        if r.patient_id not in latest:
            latest[r.patient_id] = {
                "patient_id": r.patient_id,
                "heart_rate": r.heart_rate,
                "temperature": r.temperature,
                "created_at": str(r.created_at),
            }
    return {"latest": list(latest.values())}
