# --- Этап 1: Сборщик зависимостей (builder) ---
    FROM python:3.12-slim AS builder

    # Копируем бинарный файл uv фиксированной версии из официального образа Astral
    COPY --from=ghcr.io/astral-sh/uv:0.5.11 /uv /bin/uv
    
    # Настройки uv для Docker:
    # UV_COMPILE_BYTECODE=1 — заранее компилирует .pyc файлы, чтобы приложение быстрее стартовало
    # UV_LINK_MODE=copy — копирует файлы вместо жёстких ссылок (избегает предупреждений в Docker)
    ENV UV_COMPILE_BYTECODE=1 \
        UV_LINK_MODE=copy
    
    WORKDIR /app
    
    # Сначала копируем только файлы зависимостей — этот слой закэшируется, пока не изменится uv.lock
    COPY pyproject.toml uv.lock ./
    
    # Ставим ТОЛЬКО рабочие зависимости (--no-dev), строго по uv.lock (--frozen), без установки самого проекта (--no-install-project)
    RUN uv sync --frozen --no-dev --no-install-project
    
    
    # --- Этап 2: Финальный лёгкий образ (runtime) ---
    FROM python:3.12-slim
    
    # Создаём системного пользователя без прав root для безопасности
    RUN useradd --create-home --shell /bin/bash appuser
    
    WORKDIR /app
    
    # Переносим готовое виртуальное окружение .venv из первого этапа
    COPY --from=builder /app/.venv /app/.venv
    
    # Добавляем .venv/bin в PATH, чтобы команды python, alembic и uvicorn запускались напрямую
    ENV PATH="/app/.venv/bin:$PATH" \
        PYTHONUNBUFFERED=1
    
    # Копируем код приложения и файлы миграций Alembic
    COPY alembic.ini ./
    COPY alembic ./alembic
    COPY app ./app
    
    # Переключаемся с root на обычного пользователя
    USER appuser
    
    EXPOSE 8000
    
    # При запуске контейнера сначала накатываем миграции на чистую/обновлённую БД,
    # а затем запускаем веб-сервер uvicorn на 0.0.0.0 (чтобы принимать запросы извне контейнера)
    CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]