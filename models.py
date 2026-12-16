from sqlalchemy import String, DateTime, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column
from datetime import datetime







from database import Base



class PatientDB(Base):
  __tablename__ = "patients"

  id: Mapped[int] = mapped_column(primary_key=True)
  name: Mapped[str] = mapped_column(String(100))
  age: Mapped[int]
  phone: Mapped[str] = mapped_column(String(10))
  blood_group: Mapped[str] = mapped_column(String(3))
  
class AppointmentDB(Base):
    __tablename__ = "appointments"

    id: Mapped[int] = mapped_column(primary_key=True)
    patient_id: Mapped[int] = mapped_column(ForeignKey("patients.id"))
    doctor_id: Mapped[int] = mapped_column(ForeignKey("doctors.id"))
    time: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    status: Mapped[str] = mapped_column(String(20), default="scheduled")

class DoctorDB(Base):
  __tablename__ = "doctors"

  id: Mapped[int] = mapped_column(primary_key=True)
  name: Mapped[str] = mapped_column(String(100))
  specialization: Mapped[str] = mapped_column(String(100))
  
