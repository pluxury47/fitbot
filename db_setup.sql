-- ВАЖНО:
-- Перед запуском замени значения tguser/tgpwd при необходимости.
-- Этот скрипт рассчитан на выполнение в PostgreSQL (например через psql или pgAdmin).
-- После выполнения ты сможешь использовать DATABASE_URL вида:
-- postgresql+asyncpg://tguser:tgpwd@localhost:5432/tg_bot

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'tguser') THEN
    CREATE ROLE tguser LOGIN PASSWORD 'tgpwd';
  END IF;
END $$;

DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'tg_bot') THEN
    CREATE DATABASE tg_bot OWNER tguser;
  END IF;
END $$;

-- Права пользователю на базу
GRANT CONNECT ON DATABASE tg_bot TO tguser;

-- Права в схеме public
GRANT USAGE ON SCHEMA public TO tguser;
GRANT CREATE ON SCHEMA public TO tguser;
GRANT ALL PRIVILEGES ON SCHEMA public TO tguser;
GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO tguser;
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO tguser;

-- Чтобы при создании новых таблиц/последовательностей они сразу принадлежали/были доступны
ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL PRIVILEGES ON TABLES TO tguser;

ALTER DEFAULT PRIVILEGES IN SCHEMA public
  GRANT ALL PRIVILEGES ON SEQUENCES TO tguser;

