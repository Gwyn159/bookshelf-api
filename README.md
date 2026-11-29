# BookShelf API

REST API сервис для ведения личной книжной полки. Позволяет искать книги во внешнем каталоге **Open Library**, сохранять их в **PostgreSQL** со статусом чтения, личной оценкой и заметкой, а также получать агрегированную статистику по полке.

## Стек технологий

- **Язык и фреймворк:** Python 3.12, FastAPI
- **База данных и ORM:** PostgreSQL 16, SQLAlchemy 2.0 (`psycopg`), Alembic
- **Валидация и конфигурация:** Pydantic v2, `pydantic-settings`
- **HTTP-клиент:** `httpx`
- **Пакетный менеджер и инструменты:** `uv`, `pytest`, `respx`, `ruff`
- **Контейнеризация:** Docker, Docker Compose

## Структура проекта

```text
bookshelf-api/
├── app/
│   ├── main.py             # Точка входа FastAPI и метаданные OpenAPI
│   ├── config.py           # Настройки приложения (pydantic-settings)
│   ├── db.py               # Подключение к PostgreSQL и сессии SQLAlchemy
│   ├── models.py           # ORM-модель Book и перечисление BookStatus
│   ├── schemas.py          # Pydantic-схемы запросов и ответов
│   ├── routers/
│   │   ├── health.py       # Проверка состояния сервиса и БД (/health, /health/ready)
│   │   ├── books.py        # Поиск книг через Open Library (/books/search)
│   │   ├── shelf.py        # CRUD-операции с книжной полкой (/shelf)
│   │   └── stats.py        # Статистика по полке (/stats)
│   └── services/
│       └── openlibrary.py  # Клиент внешнего API Open Library
├── alembic/                # Миграции базы данных
├── tests/                  # Автотесты (pytest + SQLite in-memory + respx)
├── Dockerfile              # Multi-stage сборка образа приложения
├── docker-compose.yml      # Запуск API и PostgreSQL с healthcheck
├── pyproject.toml          # Зависимости и настройки ruff / pytest
├── uv.lock                 # Зафиксированные версии пакетов
└── .env.example            # Шаблон переменных окружения
```

## Быстрый старт через Docker Compose

1. Клонируйте репозиторий и перейдите в директорию проекта:
   ```bash
   git clone [https://github.com/Gwyn159/bookshelf-api.git](https://github.com/Gwyn159/bookshelf-api.git)
   cd bookshelf-api
   ```

2. Создайте файл `.env` на основе шаблона `.env.example` и заполните учетные данные базы данных:
   ```bash
   cp .env.example .env
   ```
   Пример заполнения `.env`:
   ```env
   POSTGRES_USER=bookshelf
   POSTGRES_PASSWORD=bookshelf
   POSTGRES_DB=bookshelf
   POSTGRES_HOST=db
   POSTGRES_PORT=5432
   OPENLIBRARY_BASE_URL=[https://openlibrary.org](https://openlibrary.org)
   OPENLIBRARY_TIMEOUT=5
   APP_IMAGE=bookshelf:local
   ```

3. Соберите образ и запустите контейнеры в фоновом режиме:
   ```bash
   docker compose up -d --build
   ```
   При старте контейнер `app` дожидается готовности PostgreSQL (`service_healthy`), автоматически применяет миграции `alembic upgrade head` и запускает сервер на порту `8000`.

4. Откройте интерактивную документацию Swagger UI:
   - **Swagger UI:** http://localhost:8000/docs
   - **ReDoc:** http://localhost:8000/redoc

5. Остановка контейнеров:
   ```bash
   docker compose down        # остановить контейнеры, сохранив данные в volume
   docker compose down -v     # остановить контейнеры и удалить volume с базой данных
   ```

## Эндпоинты API

| Метод | Путь | Описание |
|---|---|---|
| `GET` | `/health` | Проверка жизнеспособности процесса (liveness) |
| `GET` | `/health/ready` | Проверка готовности сервиса и подключения к PostgreSQL (`SELECT 1`) |
| `GET` | `/books/search?q=&limit=` | Поиск книг во внешнем API Open Library |
| `POST` | `/shelf` | Добавить новую книгу на полку |
| `GET` | `/shelf?status=&limit=&offset=` | Получить список книг с фильтрацией по статусу (`want`, `reading`, `done`) и па