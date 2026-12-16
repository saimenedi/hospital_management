from typing import Literal

from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel, Field, AwareDatetime
from sqlalchemy import select
from sqlalchemy.orm import Session

from database import get_db
from models import PatientDB, AppointmentDB, DoctorDB

BloodGroup = Literal["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-"]

class PatientCreate(BaseModel):
  name: str = Field(min_length=2, max_length=100)
  age: int = Field(ge=0, le=120)
  phone: str = Field(pattern=r"^[6-9]\d{9}$")
  blood_group: BloodGroup

class Patient(PatientCreate):
  id: int

class PatientUpdate(BaseModel):
  name: str | None = Field(default=None, min_length=2, max_length=100)
  age: int | None = Field(default=None, ge=0, le=120)
  phone: str | None = Field(default=None, pattern=r"^[6-9]\d{9}$")
  blood_group: BloodGroup | None = None

class AppointmentCreate(BaseModel):
    patient_id: int
    doctor_id: int
    time: AwareDatetime

class Appointment(AppointmentCreate):
  id: int
  status: str

class DoctoCreate(BaseModel):
  name: str = Field(min_length=2, max_length=100)
  specialization: str = Field(min_length=2, max_length=100)

class Doctor(DoctoCreate):
  id: int


app = FastAPI(title="Hospital Management API")

@app.post("/patients", response_model=Patient, status_code=200)
def register_patient(data: PatientCreate, db: Session = Depends(get_db)):
  patient = PatientDB(**data.model_dump())
  db.add(patient)
  db.commit()
  db.refresh(patient)
  return patient

@app.get("/patients", response_model=list[Patient])
def list_patients(db: Session = Depends(get_db)):
  return db.scalars(select(PatientDB).order_by(PatientDB.id)).all()


@app.get("/patients/{patient_id}", response_model=Patient)
def get_patient(patient_id: int, db: Session = Depends(get_db)):
  patient = db.get(PatientDB, patient_id)
  if patient is None:
    raise HTTPException(status_code=404, detail="Patient not found")
  return patient

@app.delete("/patients/{patient_id}", response_model=Patient)
def delete_patient(patient_id: int, db: Session = Depends(get_db)):
  patient = db.get(PatientDB, patient_id)
  if patient is None:
    raise HTTPException(status_code=404, detail="Patient not found")

  appointment = db.scalar(
    select(AppointmentDB.id)
    .where(AppointmentDB.patient_id == patient_id)
    .limit(1)
  )
  if appointment is not None:
    raise HTTPException(
      status_code=409,
      detail="Cannot delete a patient who has appointments"
    )
  
  deleted = Patient.model_validate(patient, from_attributes=True)
  db.delete(patient)
  db.commit()
  return deleted

@app.put("/patients/{patient_id}", response_model=Patient)
def update_patient(patient_id: int, data: PatientCreate, db: Session = Depends(get_db)):
  patient = db.get(PatientDB, patient_id)
  if patient is None:
    raise HTTPException(status_code=404, detail="Patient not found")

  patient.name = data.name
  patient.age = data.age
  patient.phone = data.phone
  patient.blood_group = data.blood_group

  db.commit()

  return patient

@app.patch("/patients/{patient_id}", response_model=Patient)
def patch_patient(patient_id: int, data: PatientUpdate, db: Session = Depends(get_db)):
  patient = db.get(PatientDB, patient_id)
  if patient is None:
    raise HTTPException(status_code=404, detail="Patient not found")

  changes = data.model_dump(exclude_unset=True)

  if None in changes.values():
    raise HTTPException(status_code=422, detail="Fields cannot be null")

  for field, value in changes.items():
    setattr(patient, field, value)

  db.commit()
  return patient


@app.post("/appointments", response_model=Appointment, status_code=201)
def book_appointment(data: AppointmentCreate, db: Session = Depends(get_db)):
  if db.get(PatientDB, data.patient_id) is None:
    raise HTTPException(status_code=404, detail="Patient not found")
  
  if db.get(DoctorDB, data.doctor_id) is None:
    raise HTTPException(status_code=404, detail="Doctor not found")

  taken = db.scalar(
    select(AppointmentDB.id)
    .where(
      AppointmentDB.doctor_id == data.doctor_id,
      AppointmentDB.time == data.time,
      AppointmentDB.status == "scheduled",
    )
    .limit(1)
  )
  if taken is not None:
    raise HTTPException(status_code=409, detail="This slot is already booked")

  appointment = AppointmentDB(**data.model_dump())
  db.add(appointment)
  db.commit()
  db.refresh(appointment)
  return appointment
  
@app.get("/appointments", response_model=list[Appointment])
def list_appointments(patient_id: int, db: Session = Depends(get_db)):
  if db.get(PatientDB, patient_id) is None:
    raise HTTPException(status_code=404, detail="Patient not found")

  query = (
    select(AppointmentDB)
    .where(AppointmentDB.patient_id == patient_id)
    .order_by(AppointmentDB.time)
  )

  return db.scalars(query).all()


@app.patch("/appointments/{appointment_id}/cancel", response_model=Appointment)
def cancel_appointment(appointment_id: int, db: Session = Depends(get_db)):
  appointment = db.get(AppointmentDB, appointment_id)
  if appointment is None:
    raise HTTPException(status_code=404, detail="Appointment not found")

  if appointment.status == "cancelled":
    raise HTTPException(status_code=409, detail="Appointment is already cancelled")

  appointment.status = "cancelled"
  db.commit()
  return appointment


@app.post("/doctors",response_model=Doctor, status_code=200)
def create_doctor(data: DoctoCreate, db: Session = Depends(get_db)):
  doctor = DoctorDB(**data.model_dump())
  db.add(doctor)
  db.commit()
  db.refresh(doctor)
  return doctor

@app.get("/doctors", response_model=list[Doctor])
def list_doctors(db: Session = Depends(get_db)):
  return db.scalars(select(DoctorDB).order_by(DoctorDB.id)).all()