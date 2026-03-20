from __future__ import annotations

import asyncio
import logging
import os

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import (
    CallbackQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
)
from aiogram.client.session.aiohttp import AiohttpSession

from storage.db import SessionLocal
from storage.repository import StorageRepository
from storage.config import get_settings


router = Router()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


class MarathonFSM(StatesGroup):
    fitness = State()
    food = State()


FITNESS_QUESTIONS: list[dict] = [
    {
        "id": 1,
        "text": "В чём твой главный фокус на ближайшие 21 день?",
        "options": [
            {"id": "a", "label": "Сжечь лишнее, уменьшить объём", "scores": {"A": 3, "B": 0}},
            {"id": "b", "label": "Подтянуться, повысить тонус и форму", "scores": {"A": 0, "B": 3}},
            {"id": "ab", "label": "И то, и другое (в балансе)", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Пока сложно выбрать", "scores": {"A": 1, "B": 1}},
        ],
    },
    {
        "id": 2,
        "text": "Какие тренировки тебе легче даются/нравятся?",
        "options": [
            {"id": "a", "label": "Интенсивнее, чтобы потеть и “разгоняться”", "scores": {"A": 3, "B": 0}},
            {"id": "b", "label": "Силовые акценты, работа на мышцы и осанку", "scores": {"A": 0, "B": 3}},
            {"id": "ab", "label": "Комфортно и то, и то", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Иногда трудно — хочется мягче", "scores": {"A": 1, "B": 2}},
        ],
    },
    {
        "id": 3,
        "text": "Сколько раз в неделю реалистично тренироваться?",
        "options": [
            {"id": "a", "label": "4-5 раз", "scores": {"A": 3, "B": 0}},
            {"id": "b", "label": "2-3 раза", "scores": {"A": 0, "B": 3}},
            {"id": "ab", "label": "Трудно сказать, но хочу выстроить режим", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Больше не готов(а), но хочу максимум качества", "scores": {"A": 0, "B": 3}},
        ],
    },
    {
        "id": 4,
        "text": "Что обычно происходит, когда ты начинаешь “держать себя”?",
        "options": [
            {"id": "a", "label": "Становится легче и появляется мотивация продолжать", "scores": {"A": 2, "B": 0}},
            {"id": "b", "label": "Больше хочется стабильности и регулярных шагов", "scores": {"A": 0, "B": 2}},
            {"id": "ab", "label": "Иногда качели — то отлично, то сложно", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Боюсь перегореть или сорваться", "scores": {"A": 0, "B": 2}},
        ],
    },
    {
        "id": 5,
        "text": "Где сильнее всего хочется прогресса по ощущениям?",
        "options": [
            {"id": "a", "label": "Лишний вес/объёмы", "scores": {"A": 3, "B": 0}},
            {"id": "b", "label": "Тонус, подтянутость, “упругость”", "scores": {"A": 0, "B": 3}},
            {"id": "ab", "label": "В обоих направлениях", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Сложно отследить, но хочу лучше самочувствие", "scores": {"A": 1, "B": 1}},
        ],
    },
    {
        "id": 6,
        "text": "Тебе удобнее: тренировка как “челлендж” или как “система”?",
        "options": [
            {"id": "a", "label": "Как челлендж: есть темп и цель на “сейчас”", "scores": {"A": 3, "B": 0}},
            {"id": "b", "label": "Как система: план, прогресс, контроль техники", "scores": {"A": 0, "B": 3}},
            {"id": "ab", "label": "Чередование подходит", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Хочу больше безопасности и мягкого входа", "scores": {"A": 0, "B": 2}},
        ],
    },
    {
        "id": 7,
        "text": "Если бы нужно было выбрать один “главный эффект” — какой?",
        "options": [
            {"id": "a", "label": "Меньше объёма, больше “легкости”", "scores": {"A": 3, "B": 0}},
            {"id": "b", "label": "Подтянутое тело и визуальные изменения формы", "scores": {"A": 0, "B": 3}},
            {"id": "ab", "label": "И то, и другое", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Мне важнее комфорт и постепенность", "scores": {"A": 0, "B": 2}},
        ],
    },
    {
        "id": 8,
        "text": "Твой стиль дисциплины ближе к какому?",
        "options": [
            {"id": "a", "label": "Мне помогают напоминания и “держать темп”", "scores": {"A": 2, "B": 0}},
            {"id": "b", "label": "Мне помогает понятная структура и отслеживание прогресса", "scores": {"A": 0, "B": 2}},
            {"id": "ab", "label": "И то и то", "scores": {"A": 1, "B": 1}},
            {"id": "c", "label": "Мне нужна самая мягкая поддержка (без давления)", "scores": {"A": 0, "B": 2}},
        ],
    },
]


FOOD_QUESTIONS: list[dict] = [
    {"q": 1, "scale": "E", "text": "Когда мне плохо/стресс, я чаще ем “для успокоения”.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 2, "scale": "E", "text": "Я замечаю, что ем, даже когда физически не голоден(на), а “накрывает”.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 3, "scale": "E", "text": "После эмоциональных разговоров/волнения мне сложнее остановиться с едой.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 4, "scale": "E", "text": "Я чаще выбираю быстрые продукты (сладкое, выпечка, снеки), чтобы улучшить настроение.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 5, "scale": "I", "text": "Я часто пропускаю прием пищи или сильно сдвигаю время.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 6, "scale": "I", "text": "Бывает, что я терплю до “очень голодного” состояния, а потом переедаю.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 7, "scale": "I", "text": "Мой день по еде “рваный”: то слишком мало, то слишком много.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 8, "scale": "R", "text": "Я могу сначала “жестко ограничить себя”, а потом случается срыв.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 9, "scale": "R", "text": "Когда я сильно ограничиваю, мне становится сложнее держаться (нарастает желание).", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 10, "scale": "R", "text": "После срыва я чувствую вину/разочарование и снова начинаю “перегибать”.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 11, "scale": "D", "text": "Между основными приемами пищи я часто “перехватываю” что-то вкусное.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 12, "scale": "D", "text": "У меня бывают периоды усиленной тяги к сладкому/сдобе/десертам.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 13, "scale": "D", "text": "Иногда я начинаю перекус, но он превращается в заметно больший прием пищи.", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
    {"q": 14, "scale": "D", "text": "Мне сложно остановиться, когда начинается “вкусное” (чипсы/сладости/выпечка).", "options": [("never", "никогда"), ("rare", "редко"), ("sometimes", "иногда"), ("often", "часто")]},
]


SCALE_POINTS: dict[str, int] = {"never": 0, "rare": 1, "sometimes": 2, "often": 3}


def _fitness_keyboard(q_index: int) -> InlineKeyboardMarkup:
    q = FITNESS_QUESTIONS[q_index]
    buttons: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for opt in q["options"]:
        row.append(
            InlineKeyboardButton(
                text=opt["label"],
                callback_data=f"fit:{q_index}:{opt['id']}",
            )
        )
        # 2 кнопки в ряд
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def _food_keyboard(q_index: int) -> InlineKeyboardMarkup:
    q = FOOD_QUESTIONS[q_index]
    buttons = [
        [
            InlineKeyboardButton(text=label, callback_data=f"food:{q_index}:{opt_id}")
        ]
        for opt_id, label in q["options"]
    ]
    # сделаем 2 в ряд для удобства
    compact: list[list[InlineKeyboardButton]] = []
    for i in range(0, len(buttons), 2):
        compact.append(buttons[i] + buttons[i + 1] if i + 1 < len(buttons) else buttons[i])
    return InlineKeyboardMarkup(inline_keyboard=compact)


def _determine_program(score_a: int, score_b: int) -> str:
    if score_a >= score_b:
        return "A"
    return "B"


def _compute_food_type(food_sums: dict[str, int]) -> int:
    # max по категории: E/I/R/D
    best_scale = max(food_sums.items(), key=lambda x: x[1])[0]
    return {"E": 1, "I": 2, "R": 3, "D": 4}[best_scale]


def _food_result_text(food_type: int, food_sums: dict[str, int]) -> str:
    titles = {
        1: ("Эмоциональное переедание", "E"),
        2: ("Нерегулярный режим", "I"),
        3: ("Жесткий контроль и срывы", "R"),
        4: ("Тяга к сладкому/перекусы и потеря контроля", "D"),
    }
    title, scale = titles[food_type]
    s = (
        f"Твой тип питания по тесту: *{title}*.\n\n"
        f"Сильнее всего выражена шкала: *{scale}* "
        f"(E={food_sums['E']}, I={food_sums['I']}, R={food_sums['R']}, D={food_sums['D']}).\n\n"
        "Это не диагноз. Это подсказка, какую продуктовую корзину и стратегию держать 21 день."
    )
    return s


def _food_basket_text(food_type: int) -> str:
    common = (
        "Ежедневные правила (база):\n"
        "• Белок в каждом основном приёме пищи\n"
        "• Овощи/салат 1–2 порции в день\n"
        "• Углеводы — по цели, чаще “сложные” (гречка/овсянка/рис/картофель)\n"
        "• Вода: ориентир 1.5–2.0 л (если нет противопоказаний)\n"
    )

    if food_type == 1:
        extra = (
            "Твоя корзина (Type 1, E):\n"
            "Выбирай сытные “анти-эмо” продукты: творог/греческий йогурт, яйца, рыба.\n"
            "Сладкое не запрещаем: лучше планово и после белка (например, йогурт+ягоды вместо “перебора”).\n\n"
            "Что в магазине:\n"
            "• греческий йогурт/творог\n"
            "• яйца\n"
            "• курица/индейка, рыба\n"
            "• овсянка/гречка/рис\n"
            "• ягоды (заморозка ок), овощи\n"
            "• специи/корица\n"
        )
    elif food_type == 2:
        extra = (
            "Твоя корзина (Type 2, I):\n"
            "Главная цель — стабильный режим: не пропускать и не терпеть “до очень голодного”.\n"
            "Перекус по расписанию, а не по эмоциям.\n\n"
            "Что в магазине:\n"
            "• творог/йогурт\n"
            "• орехи порционно, фрукты (яблоко/банан)\n"
            "• яйца, курица/рыба\n"
            "• крупы (овсянка/гречка/рис)\n"
            "• замороженные овощи\n"
        )
    elif food_type == 3:
        extra = (
            "Твоя корзина (Type 3, R):\n"
            "Снижает качели стратегия “мягкого контроля”: сначала белок, потом вкус.\n"
            "Никаких “сорвалось — значит всё”: после срыва возвращаемся к плану.\n\n"
            "Что в магазине:\n"
            "• творог/йогурт\n"
            "• овсянка\n"
            "• ягоды/фрукты\n"
            "• курица/рыба/яйца\n"
            "• специи (корица/какао без сахара по желанию)\n"
        )
    else:
        extra = (
            "Твоя корзина (Type 4, D):\n"
            "Перекусы только “по шаблону”: белок + объём/клетчатка.\n"
            "Чипсы/снеки заменяем на порционную альтернативу (орехи порционно, домашние варианты).\n\n"
            "Что в магазине:\n"
            "• творог/йогурт\n"
            "• ягоды/фрукты\n"
            "• овощи\n"
            "• орехи порционно\n"
            "• овсянка\n"
        )

    return common + "\n" + extra


def _recipes_text() -> str:
    return (
        "2 рецепта (для марафона)\n\n"
        "Рецепт 1: Чаша с курицей и овощами + соус йогурт-лимон\n"
        "Идея: белковый ужин, который снижает тягу вечером.\n"
        "На порцию: курица/индейка + овощи + греческий йогурт/йогурт без сахара + лимон/специи.\n\n"
        "Шаги: (1) курицу доведи до готовности, (2) овощи быстро обжарь или сделай салат, (3) соус: йогурт+лимон+специи, (4) собери в чаше.\n\n"
        "Рецепт 2: Овсянка на ночь с творогом и ягодами\n"
        "Идея: удобный перекус/завтрак, который гасит тягу к сладкому.\n"
        "Смешай на ночь: овсянка + творог + йогурт (или молоко/вода по переносимости) + ягоды + корица.\n"
        "Утром можно есть как есть или слегка подогреть.\n"
    )

def get_bot_token() -> str:
    # Храним токен в переменных окружения (через .env/python-dotenv).
    # Важно: не коммитить токен в репозиторий.
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("BOT_TOKEN не задан. Заполни .env или переменную окружения.")
    return token


def get_proxy_url() -> str | None:
    proxy_url = os.getenv("PROXY_URL", "").strip()
    if not proxy_url:
        return None
    return proxy_url


@router.message(CommandStart())
async def start_handler(message: Message, state: FSMContext) -> None:
    logger.info("Start received from telegram_id=%s", message.from_user.id)
    async with SessionLocal() as session:
        user = await StorageRepository.upsert_user(
            session,
            telegram_id=message.from_user.id,
            tg_username=message.from_user.username,
            tg_first_name=message.from_user.first_name,
        )
        session.add(user)
        await session.commit()

    await state.clear()
    await state.set_state(MarathonFSM.fitness)
    await state.update_data(
        fit_index=0,
        score_a=0,
        score_b=0,
        fit_answers=[],
    )
    await message.answer(
        "Привет! Я бот марафона на 21 день.\n\n"
        "Чтобы подобрать программу, пройди фитнес-анкету (8 вопросов). "
        "Отвечай кнопками."
    )
    await send_fitness_question(message, state)


async def send_fitness_question(message: Message, state: FSMContext) -> None:
    data = await state.get_data()
    fit_index = int(data["fit_index"])
    total = len(FITNESS_QUESTIONS)
    q = FITNESS_QUESTIONS[fit_index]
    await message.answer(
        f"Фитнес-анкетирование: вопрос {fit_index+1}/{total}\n\n{q['text']}",
        reply_markup=_fitness_keyboard(fit_index),
    )


@router.callback_query(F.data.startswith("fit:"))
async def fitness_callback(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    try:
        current_state = await state.get_state()

        payload = (query.data or "").split(":")
        if len(payload) != 3:
            logger.warning("fitness_callback: bad callback_data=%s", query.data)
            return
        _, q_index_s, opt_id = payload
        q_index = int(q_index_s)

        data = await state.get_data()
        expected_index = int(data.get("fit_index", 0))

        logger.info(
            "fitness_callback: tg_id=%s current_state=%s q_index=%s expected_index=%s opt_id=%s",
            query.from_user.id,
            current_state,
            q_index,
            expected_index,
            opt_id,
        )

        if current_state != MarathonFSM.fitness.state:
            return
        if q_index != expected_index:
            logger.warning("fitness_callback: ignored due to index mismatch (q_index=%s expected=%s)", q_index, expected_index)
            return

        q = FITNESS_QUESTIONS[q_index]
        option = next(o for o in q["options"] if o["id"] == opt_id)

        score_a = int(data.get("score_a", 0)) + int(option["scores"].get("A", 0))
        score_b = int(data.get("score_b", 0)) + int(option["scores"].get("B", 0))
        answers = list(data.get("fit_answers", []))
        answers.append({"q": q["id"], "option": opt_id})

        next_index = q_index + 1
        await state.update_data(
            score_a=score_a,
            score_b=score_b,
            fit_answers=answers,
            fit_index=next_index,
        )

        if next_index < len(FITNESS_QUESTIONS):
            # отправляем следующий вопрос через Message вместо edit
            await query.message.answer(
                f"Фитнес-анкетирование: вопрос {next_index+1}/{len(FITNESS_QUESTIONS)}\n\n{FITNESS_QUESTIONS[next_index]['text']}",
                reply_markup=_fitness_keyboard(next_index),
            )
            return

        assigned_program = _determine_program(score_a, score_b)

        # сохраняем результат в БД
        async with SessionLocal() as session:
            await StorageRepository.set_fitness_test_result(
                session,
                query.from_user.id,
                assigned_program=assigned_program,
                result_json={
                    "score_a": score_a,
                    "score_b": score_b,
                    "answers": answers,
                },
            )
            await session.commit()

        await state.set_state(MarathonFSM.food)
        await state.update_data(
            food_index=0,
            food_answers=[],
            food_sums={"E": 0, "I": 0, "R": 0, "D": 0},
        )

        # стартуем тест пищевого поведения
        q0 = FOOD_QUESTIONS[0]
        await query.message.answer(
            "Отлично! Теперь тест пищевого поведения (14 вопросов)."
            f"\nВопрос 1/14:\n{q0['text']}",
            reply_markup=_food_keyboard(0),
        )
    except Exception:
        logger.exception("fitness_callback failed")
        if query.message:
            await query.message.answer(
                "Упс, ошибка при обработке ответа. Попробуй заново: отправь /start."
            )


@router.callback_query(F.data.startswith("food:"))
async def food_callback(query: CallbackQuery, state: FSMContext) -> None:
    await query.answer()
    current_state = await state.get_state()
    if current_state != MarathonFSM.food.state:
        return
    data = await state.get_data()
    food_index = int(data.get("food_index", 0))

    payload = query.data.split(":")
    _, q_index_s, opt_id = payload
    q_index = int(q_index_s)
    if q_index != food_index:
        # чтобы не ломать прогресс, игнорируем невалидные нажатия
        return

    q = FOOD_QUESTIONS[q_index]
    points = SCALE_POINTS[opt_id]

    food_answers = list(data.get("food_answers", []))
    food_answers.append({"q": q["q"], "scale": q["scale"], "option": opt_id, "points": points})

    food_sums = dict(data.get("food_sums", {"E": 0, "I": 0, "R": 0, "D": 0}))
    food_sums[q["scale"]] = int(food_sums[q["scale"]]) + points

    next_index = q_index + 1
    await state.update_data(
        food_index=next_index,
        food_answers=food_answers,
        food_sums=food_sums,
    )

    if next_index < len(FOOD_QUESTIONS):
        nq = FOOD_QUESTIONS[next_index]
        await query.message.answer(
            f"Вопрос {next_index+1}/14:\n{nq['text']}",
            reply_markup=_food_keyboard(next_index),
        )
        return

    # финал теста
    food_type = _compute_food_type(food_sums)
    await state.clear()

    async with SessionLocal() as session:
        await StorageRepository.set_food_test_result(
            session,
            query.from_user.id,
            food_type=food_type,
            result_json={"food_sums": food_sums, "answers": food_answers},
        )
        await session.commit()

    # выдаём результат + корзину + рецепты
    # На некоторых конфигурациях Telegram/aiogram parse_mode может быть не поддержан.
    # Чтобы не ломать сценарий, отправляем как обычный текст.
    await query.message.answer(_food_result_text(food_type, food_sums))
    await query.message.answer(_food_basket_text(food_type))
    await query.message.answer(_recipes_text())


@router.message()
async def fallback(message: Message) -> None:
    text = (message.text or "").strip().lower()
    if text in {"готов", "готова", "готов(а)", "готово", "start"}:
        await message.answer("Отлично. Дальше добавим анкетирование. (Пока заглушка.)")
    else:
        await message.answer(
            "Я пока в режиме разработки. Нажми /start, чтобы начать."
        )


async def main() -> None:
    # Проверяем, что storage-конфиг доступен (DATABASE_URL).
    _ = get_settings()

    proxy_url = get_proxy_url()
    session = AiohttpSession(proxy=proxy_url) if proxy_url else None

    bot = Bot(get_bot_token(), session=session)
    dp = Dispatcher()
    dp.include_router(router)

    logger.info("Bot polling starting (proxy=%s)", proxy_url or "none")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

