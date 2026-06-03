from datetime import datetime
from typing import Literal
from sqlalchemy import String, Float, DateTime, JSON, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.session import Base
import uuid


class Incident(Base):
    __tablename__ = "incidents"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, index=True)
    channel: Mapped[str] = mapped_column(String)
    language: Mapped[str] = mapped_column(String, default="en")

    location_raw: Mapped[str | None] = mapped_column(Text, nullable=True)
    lat: Mapped[float | None] = mapped_column(Float, nullable=True)
    lng: Mapped[float | None] = mapped_column(Float, nullable=True)

    urgency: Mapped[str] = mapped_column(String, default="medium")
    injuries: Mapped[list] = mapped_column(JSON, default=list)

    hospital_dispatched: Mapped[str | None] = mapped_column(String, nullable=True)
    ambulance_eta_minutes: Mapped[int | None] = mapped_column(nullable=True)
    police_notified: Mapped[bool] = mapped_column(default=False)
    family_notified: Mapped[bool] = mapped_column(default=False)

    stabilized_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
