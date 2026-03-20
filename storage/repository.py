from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from .models import DailyCheckin, QuestionnaireResult, User


class StorageRepository:
    @staticmethod
    async def get_user(session: AsyncSession, telegram_id: int) -> User | None:
        q = select(User).where(User.telegram_id == telegram_id)
        res = await session.execute(q)
        return res.scalar_one_or_none()

    @staticmethod
    async def upsert_user(
        session: AsyncSession,
        *,
        telegram_id: int,
        tg_username: str | None = None,
        tg_first_name: str | None = None,
    ) -> User:
        user = await StorageRepository.get_user(session, telegram_id)
        if user is None:
            user = User(
                telegram_id=telegram_id,
                tg_username=tg_username,
                tg_first_name=tg_first_name,
            )
            session.add(user)
            return user

        user.tg_username = tg_username
        user.tg_first_name = tg_first_name
        return user

    @staticmethod
    async def update_user_preferences(
        session: AsyncSession,
        telegram_id: int,
        *,
        timezone: str | None = None,
        preferred_notification_time: Any = None,
    ) -> None:
        user = await StorageRepository.get_user(session, telegram_id)
        if user is None:
            raise RuntimeError(f"User {telegram_id} not found")

        user.timezone = timezone
        user.preferred_notification_time = preferred_notification_time

    @staticmethod
    async def assign_program(session: AsyncSession, telegram_id: int, program: str) -> None:
        if program not in ("A", "B"):
            raise ValueError("program must be 'A' or 'B'")

        user = await StorageRepository.get_user(session, telegram_id)
        if user is None:
            raise RuntimeError(f"User {telegram_id} not found")

        user.assigned_program = program

    @staticmethod
    async def set_marathon_start(
        session: AsyncSession,
        telegram_id: int,
        *,
        start_at,
        status: str = "active",
        current_day: int = 1,
    ) -> None:
        user = await StorageRepository.get_user(session, telegram_id)
        if user is None:
            raise RuntimeError(f"User {telegram_id} not found")

        user.marathon_start_at = start_at
        user.marathon_status = status
        user.current_day = current_day

    @staticmethod
    async def set_food_test_result(
        session: AsyncSession,
        telegram_id: int,
        *,
        food_type: int,
        result_json: Mapping[str, Any],
        questionnaire_key: str = "food_behavior_test",
    ) -> None:
        user = await StorageRepository.get_user(session, telegram_id)
        if user is None:
            raise RuntimeError(f"User {telegram_id} not found")

        user.food_type = food_type

        q = select(QuestionnaireResult).where(
            QuestionnaireResult.user_id == telegram_id,
            QuestionnaireResult.questionnaire_key == questionnaire_key,
        )
        res = await session.execute(q)
        existing = res.scalar_one_or_none()
        if existing is None:
            session.add(
                QuestionnaireResult(
                    user_id=telegram_id,
                    questionnaire_key=questionnaire_key,
                    result_json=dict(result_json),
                )
            )
        else:
            existing.result_json = dict(result_json)

    @staticmethod
    async def upsert_questionnaire_result(
        session: AsyncSession,
        telegram_id: int,
        *,
        questionnaire_key: str,
        result_json: Mapping[str, Any],
    ) -> None:
        q = select(QuestionnaireResult).where(
            QuestionnaireResult.user_id == telegram_id,
            QuestionnaireResult.questionnaire_key == questionnaire_key,
        )
        res = await session.execute(q)
        existing = res.scalar_one_or_none()
        if existing is None:
            session.add(
                QuestionnaireResult(
                    user_id=telegram_id,
                    questionnaire_key=questionnaire_key,
                    result_json=dict(result_json),
                )
            )
        else:
            existing.result_json = dict(result_json)

    @staticmethod
    async def set_fitness_test_result(
        session: AsyncSession,
        telegram_id: int,
        *,
        assigned_program: str,
        result_json: Mapping[str, Any],
        questionnaire_key: str = "fitness_questionnaire",
    ) -> None:
        await StorageRepository.assign_program(session, telegram_id, assigned_program)
        await StorageRepository.upsert_questionnaire_result(
            session,
            telegram_id,
            questionnaire_key=questionnaire_key,
            result_json=result_json,
        )

    @staticmethod
    async def upsert_daily_checkin(
        session: AsyncSession,
        telegram_id: int,
        *,
        day_number: int,
        status: str,
        reason: str | None = None,
        answer_payload: Mapping[str, Any] | None = None,
    ) -> None:
        q = select(DailyCheckin).where(
            DailyCheckin.user_id == telegram_id,
            DailyCheckin.day_number == day_number,
        )
        res = await session.execute(q)
        existing = res.scalar_one_or_none()

        payload_dict = dict(answer_payload) if answer_payload is not None else None

        if existing is None:
            session.add(
                DailyCheckin(
                    user_id=telegram_id,
                    day_number=day_number,
                    status=status,
                    reason=reason,
                    answer_payload=payload_dict,
                )
            )
        else:
            existing.status = status
            existing.reason = reason
            existing.answer_payload = payload_dict

    @staticmethod
    async def get_daily_checkin(
        session: AsyncSession, telegram_id: int, *, day_number: int
    ) -> DailyCheckin | None:
        q = select(DailyCheckin).where(
            DailyCheckin.user_id == telegram_id,
            DailyCheckin.day_number == day_number,
        )
        res = await session.execute(q)
        return res.scalar_one_or_none()

