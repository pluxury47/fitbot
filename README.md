# TG Bot (21-day online fitness marathon)

## Storage (PostgreSQL)
Хранилище поднято на PostgreSQL через SQLAlchemy async.

## Запуск локально (или на сервере)
1) Установи зависимости:
`pip install -r requirements.txt`
2) Задай переменные окружения `BOT_TOKEN` и `DATABASE_URL` (через `.env` или env-vars).
3) Создай таблицы:
`python init_db.py`
4) Запусти бота:
`python main.py`

### 0) Создать пользователя и базу
1) Открой `db_setup.sql` и при необходимости замени значения `tguser/tgpwd`.
2) Выполни скрипт в PostgreSQL через `psql` или pgAdmin.

После этого доступна база `tg_bot` и пользователь `tguser`.

1) Установи зависимости:
`pip install -r requirements.txt`

2) Задай переменную окружения `DATABASE_URL`, например:
`postgresql+asyncpg://tguser:tgpwd@localhost:5432/tg_bot`

Важно: должна быть именно `postgresql+asyncpg://...` (без опечаток).

3) Создай таблицы:
`python init_db.py`

## Деплой в облако (Render)
Бот работает через long polling, поэтому удобнее запускать как **Background Worker**.
Start command (пример):
`python init_db.py && python main.py`
В переменные окружения Worker добавь:
- `BOT_TOKEN`
- `DATABASE_URL`

