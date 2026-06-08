"""日任务 & 日记录"""
import uuid
from typing import Optional
from datetime import datetime, date
from sqlalchemy import String, Integer, Float, Boolean, DateTime, ForeignKey, Text, Date, func
from sqlalchemy.orm import Mapped, mapped_column
from utils.db import Base


class DailyTask(Base):
    __tablename__ = "tasks"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), default="default")
    goal_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("goals.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(300))
    note: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(20), default="open")  # open/partial/done/deferred
    is_essential: Mapped[bool] = mapped_column(Boolean, default=False)
    planned_date: Mapped[date] = mapped_column(Date, default=date.today)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime, nullable=True)


class DayRecord(Base):
    __tablename__ = "day_records"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), default="default")
    day: Mapped[date] = mapped_column(Date, default=date.today, unique=True)
    completion: Mapped[float] = mapped_column(Float, default=0.0)
    reflected: Mapped[bool] = mapped_column(Boolean, default=False)
    reflection_text: Mapped[str] = mapped_column(Text, default="")
    goal_ids: Mapped[str] = mapped_column(Text, default="[]")  # JSON array string
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class ScheduleEvent(Base):
    __tablename__ = "schedule_events"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id"), default="default")
    title: Mapped[str] = mapped_column(String(300))
    time_str: Mapped[str] = mapped_column(String(10))  # "10:00"
    duration_min: Mapped[int] = mapped_column(Integer, default=30)
    recurring_rule: Mapped[str] = mapped_column(String(100), default="")  # "daily/weekday/weekly" or empty
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, default=0)
