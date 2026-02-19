from pydantic import BaseModel


class ReadingCreate(BaseModel):
    patient_id: int
    heart_rate: int
    temperature: float


class ReadingOut(ReadingCreate):
    id: int

    class Config:
        from_attributes = True


class AlertOut(BaseModel):
    id: int
    patient_id: int
    alert_type: str
    message: str
    is_active: bool

    class Config:
        from_attributes = True
