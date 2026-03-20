from __future__ import annotations

import datetime as dt
from typing import Any

from sqlalchemy import DateTime, ForeignKey, SmallInteger, String, Time, Text, func
from sqlalchemy import CheckConstraint, UniqueConstraint
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    telegram_id: Mapped[int] = mapped_column(primary_key=True)

    tg_username: Mapped[str | None] = mapped_column(String(64), nullable=True)
    tg_first_name: Mapped[str | None] = mapped_column(String(128), nullable=True)

    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)
    preferred_notification_time: Mapped[dt.time | None] = mapped_column(Time, nullable=True)

    assigned_program: Mapped[str | None] = mapped_column(String(1), nullable=True)  # "A" or "B"
    food_type: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)  # 1..4

    marathon_start_at: Mapped[dt.datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    marathon_status: Mapped[str] = mapped_column(
        String(32), nullable=False, server_default="registered"
    )
    current_day: Mapped[int] = mapped_column(
        SmallInteger, nullable=False, server_default="1"
    )

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )

    questionnaire_results: Mapped[list["QuestionnaireResult"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )
    daily_checkins: Mapped[list["DailyCheckin"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    __table_args__ = (
        CheckConstraint(
            "(assigned_program IS NULL) OR (assigned_program IN ('A','B'))",
            name="ck_users_assigned_program",
        ),
        CheckConstraint(
            "(food_type IS NULL) OR (food_type BETWEEN 1 AND 4)",
            name="ck_users_food_type",
        ),
    )


class QuestionnaireResult(Base):
    __tablename__ = "questionnaire_results"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.telegram_id", ondelete="CASCADE"), index=True
    )
    questionnaire_key: Mapped[str] = mapped_column(String(64), nullable=False)
    result_json: Mapped[dict[str, Any]] = mapped_column(JSONB, nullable=False)

    created_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="questionnaire_results")

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "questionnaire_key",
            name="uq_questionnaire_results_user_key",
        ),
    )


class DailyCheckin(Base):
    __tablename__ = "daily_checkins"

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.telegram_id", ondelete="CASCADE"), primary_key=True
    )
    day_number: Mapped[int] = mapped_column(SmallInteger, primary_key=True)

    status: Mapped[str] = mapped_column(String(16), nullable=False)  # done/later/missed
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    answer_payload: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)

    checked_in_at: Mapped[dt.datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )

    user: Mapped[User] = relationship(back_populates="daily_checkins")

    __table_args__ = (
        CheckConstraint(
            "status IN ('done','later','missed')",
            name="ck_daily_checkins_status",
        ),
        CheckConstraint(
            "day_number BETWEEN 1 AND 21",
            name="ck_daily_checkins_day_number",
        ),
    )

