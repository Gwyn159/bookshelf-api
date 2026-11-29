# AGENTS.md

Инструкции для ИИ-агента (Cursor) в проекте **BookShelf API**.

## Проект

Бэкенд личной книжной полки. Поиск книг через Open Library (внешний API, без ключа), хранение полки в PostgreSQL, статистика. Фронтенда нет, авторизации в v1 нет.

Это учебный проект (курсовая по DevOps), который защищается очно: код должен быть простым и понятным студенту. Требования, которые нужно выполнить: блок А (базовый проект) и блок Б (CI/CD и мониторинг). Блок В (нагрузочное тестирование, реестр с откатом, модули) пока **не реализуем**, но и не блокируем его: например, адрес внешнего API берётся из env.

Среда: разработка и сборка на macOS (Apple Silicon возможен), Docker Desktop, пакетный менеджер **uv**; деплой на отдельном **Windows PC** (Docker Desktop, Linux-контейнеры, без виртуальных машин). Репозиторий на **GitHub**, CI/CD на **Jenkins** (требование задания для GitHub), реестр образов **GHCR**.

## Стек

Python 3.12, FastAPI (sync-эндпоинты), SQLAlchemy 2.0 (`Mapped`/`mapped_column`, драйвер `postgresql+psycopg`), Alembic, PostgreSQL 16, httpx (sync), pydantic v2 + pydantic-settings, pytest + respx, ruff, prometheus-fastapi-instrumentator, Docker Compose, Jenkins, Prometheus, Grafana.

Не менять стек и не добавлять зависимости без явной необходимости. Если добавляешь зависимость, укажи это в ответе.

## Структура репозитория

```
bookshelf-api/
├── app/
│   ├── __init__.py
│   ├── main.py                 # создание FastAPI, подключение роутеров, метрик
│   ├── config.py               # Settings (pydantic-settings)
│   ├── db.py                   # engine, SessionLocal, get_db
│   ├── models.py               # ORM-модель Book
│   ├── schemas.py              # Pydantic-схемы (Create/Update/Read, Stats, SearchResult)
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── health.py           # /health, /health/ready
│   │   ├── books.py            # /books/search
│   │   ├── shelf.py            # CRUD /shelf
│   │   └── stats.py            # /stats
│   └── services/
│       ├── __init__.py
│       └── openlibrary.py      # клиент внешнего API
├── alembic/
│   ├── env.py
│   └── versions/
├── alembic.ini
├── tests/
│   ├── conftest.py
│   ├── test_health.py
│   ├── test_shelf.py
│   ├── test_stats.py
│   └── test_search.py
├── monitoring/
│   ├── prometheus/
│   │   └── prometheus.yml
│   └── grafana/
│       ├── provisioning/
│       │   ├── datasources/datasource.yml
│       │   └── dashboards/dashboards.yml
│       └── dashboards/
│           └── bookshelf.json
├── scripts/
│   ├── deploy.ps1              # PowerShell, запускается Jenkins на Windows deploy-агенте
│   └── smoke.ps1               # проверка /health после деплоя
├── docs/                       # материалы для отчёта: схема, скриншоты
├── Dockerfile
├── .dockerignore
├── docker-compose.yml
├── Jenkinsfile
├── pyproject.toml              # зависимости (uv), ruff, pytest
├── uv.lock                     # коммитим
├── .python-version
├── .env.example                # коммитим
├── .env                        # НЕ коммитим
├── .gitignore
├── .gitattributes              # * text=auto eol=lf
├── AGENTS.md
└── README.md
```

## API

| Метод | Путь | Описание |
|---|---|---|
| GET | `/health` | liveness, `{"status":"ok"}` |
| GET | `/health/ready` | проверка БД (`SELECT 1`), иначе 503 |
| GET | `/books/search?q=&limit=` | поиск в Open Library, ответ упрощается до `title, author, year, ol_key, cover_id` |
| POST | `/shelf` | добавить книгу |
| GET | `/shelf?status=&limit=&offset=` | список с фильтром и пагинацией |
| GET | `/shelf/{id}` | одна книга |
| PATCH | `/shelf/{id}` | частичное обновление статуса, оценки, заметки |
| DELETE | `/shelf/{id}` | удалить |
| GET | `/stats` | количество книг по статусам, средняя оценка (агрегация в БД) |
| GET | `/metrics` | метрики Prometheus |

Модель `Book`: `id`, `ol_key` (nullable, без unique), `title`, `author`, `first_publish_year`, `status` (`want|reading|done`), `rating` (1–5, nullable), `note`, `created_at`, `updated_at`.

Коды ошибок: нет записи → 404, невалидные данные → 422, внешний API вернул ошибку/недоступен → 502, таймаут → 504.

## Команды (uv, macOS)

```bash
uv sync                                   # установить зависимости из uv.lock
uv add <package>                          # добавить зависимость
uv add --dev <package>                    # добавить dev-зависимость
uv run uvicorn app.main:app --reload      # запуск локально
uv run alembic upgrade head               # применить миграции
uv run alembic revision --autogenerate -m "msg"
uv run ruff check .                       # линтер
uv run ruff format --check .              # проверка форматирования
uv run pytest                             # тесты
docker compose up -d --build              # весь стек локально
docker compose down                       # остановка (без -v)
```

Не используй `pip`, `requirements.txt`, `poetry`. Всё через uv и `pyproject.toml`. Shell-скрипты внутри Docker-образа должны иметь LF-окончания строк.

## Соглашения по коду

- Type hints везде. Схемы Pydantic отдельно от ORM-моделей.
- Конфигурация только через `Settings` из `app/config.py`. Без `os.environ` по коду.
- Внешний API: адрес `OPENLIBRARY_BASE_URL`, таймаут `OPENLIBRARY_TIMEOUT`. Все вызовы только через `app/services/openlibrary.py`.
- Сессия БД выдаётся через `Depends(get_db)`. Бизнес-логику не смешивать с роутерами сверх необходимого.
- Эндпоинты: `response_model`, `tags`, `summary`, описания и `responses` для 404/502/504. Swagger UI должен быть самодокументирован.
- Код простой и читаемый, без лишних абстракций и паттернов. Комментарии только там, где неочевидно.
- Изменение схемы БД только через миграцию Alembic. Проверяй сгенерированную миграцию (Enum в PostgreSQL).
- Тесты не ходят в сеть: Open Library мокается через `respx`. БД в тестах: SQLite in-memory с `dependency_overrides`.

## Переменные окружения

Список в `.env.example`. Новая переменная добавляется туда сразу же, значения-секреты оставляются пустыми.

```
POSTGRES_USER=
POSTGRES_PASSWORD=
POSTGRES_DB=
POSTGRES_HOST=db
POSTGRES_PORT=5432
OPENLIBRARY_BASE_URL=https://openlibrary.org
OPENLIBRARY_TIMEOUT=5
APP_IMAGE=bookshelf:local
GRAFANA_ADMIN_PASSWORD=
```

## Docker и compose

- `Dockerfile`: база `python:3.12-slim`; uv ставится копированием бинаря из официального образа (`COPY --from=ghcr.io/astral-sh/uv:<версия> /uv /bin/uv`, версию закрепить); зависимости ставятся `uv sync --frozen --no-dev` отдельным слоем до копирования кода. Multi-stage и непривилегированный пользователь допустимы сразу (пригодится в блоке В).
- `docker-compose.yml`: сервисы `app`, `db`, `prometheus`, `grafana`. У `app`: `image: ${APP_IMAGE}` + `build: .`. Именованные volumes для БД, Prometheus и Grafana.
- Healthcheck у `db` (`pg_isready`) и `app` (запрос к `/health`; в slim-образе нет `curl`, использовать python/urllib). `app.depends_on.db.condition: service_healthy`.
- Внутри контейнера хост БД — `db`, не `localhost`.
- Миграции применяются при старте приложения до запуска uvicorn.
- **Архитектура:** образ для деплоя собирается под `linux/amd64` (`docker buildx build --platform linux/amd64`), потому что Mac может быть `arm64`, а Windows PC `amd64`.

## Мониторинг

`prometheus-fastapi-instrumentator`, исключить из метрик `/metrics` и `/health`. Prometheus собирает метрики с `app:8000`. Grafana настраивается через provisioning (datasource + дашборд из JSON в репозитории). Дашборд: RPS, доля 5xx, p95 латентности по хэндлерам, запросы в обработке. Перед использованием готового дашборда проверь совместимость имён метрик с instrumentator.

## CI/CD (Jenkins)

Репозиторий на GitHub, поэтому CI/CD через Jenkins (`Jenkinsfile` в корне, declarative pipeline).

- Jenkins controller работает на Mac. Узел `build` = Built-In узел Mac. Узел `deploy` = Windows PC, inbound-агент (WebSocket), запущенный в пользовательской сессии (не как служба, Docker Desktop работает только в сессии).
- Стадии: `Lint` → `Test` → `Build & Push` → `Deploy` → `Smoke`. Падение lint или test останавливает пайплайн до сборки и деплоя. `Lint`, `Test`, `Build & Push` идут на `agent { label 'build' }`, `Deploy` и `Smoke` на `agent { label 'deploy' }`.
- Образ: `ghcr.io/<owner>/bookshelf-api`, теги: короткий SHA коммита и `latest`. Сборка: `docker buildx build --platform linux/amd64 --push`. Deploy-машина образы не собирает, а делает `docker compose pull` и `up -d --no-build`.
- Секреты только через Jenkins Credentials (`withCredentials`): токены GHCR (push на Mac, pull на Windows), `POSTGRES_PASSWORD`, `GRAFANA_ADMIN_PASSWORD`. Не печатать их в лог. Для `docker login` использовать `--password-stdin`.
- Windows-деплой: скрипты PowerShell (`scripts/deploy.ps1`, `scripts/smoke.ps1`), вызываются шагом `powershell`. Файлы копируются в `C:\bookshelf` (`docker-compose.yml` и `monitoring/`). Секреты передаются переменными окружения процесса для подстановки `${...}` в compose; если пишется `.env`, то в UTF-8 без BOM.
- В PowerShell проверяй код возврата native-команд (`$LASTEXITCODE`) и завершай скрипт `exit $LASTEXITCODE`, иначе шаг останется зелёным при ошибке.
- `Jenkinsfile` держи тонким: основная логика в `scripts/`. На Mac в `environment` добавь в `PATH` каталоги с `uv` и `docker` (у сервиса Jenkins урезанный PATH).
- `smoke.ps1`: `curl.exe -fsS --retry ... --retry-connrefused` на `/health` и `/health/ready` (именно `curl.exe`, не алиас `curl`).
- Триггер: Poll SCM (webhook GitHub не достучится до Jenkins в локальной сети).

## Границы

- Никогда не читай, не выводи и не коммить `.env` и реальные секреты. В репозитории только `.env.example`.
- Не добавляй пароли, токены и ключи в код, compose, Dockerfile, Jenkinsfile.
- Не выполняй `docker compose down -v`, `git push --force`, `git reset --hard`, удаление volumes и подобные разрушающие команды без явной просьбы.
- Не реализуй функциональность вне описанной (авторизацию, фронтенд, Redis, нагрузочные тесты), если об этом не просили.
- Не копируй код из шаблонов (full-stack-fastapi-template и т. п.): всё пишется самостоятельно.

## Определение «готово»

Перед тем как назвать задачу выполненной:
1. `uv run ruff check .`, `uv run ruff format --check .` и `uv run pytest` проходят.
2. Если менялись модели: есть миграция, и она применяется на чистой БД.
3. Если менялись Docker/compose: `docker compose up -d --build` даёт `healthy` у `db` и `app`.
4. `.env.example` и `AGENTS.md` обновлены, если появились новые переменные, команды или структура.

В ответе говори только о том, что действительно запускал и видел. Не утверждай, что проверил код, если не запускал его.

Формат ответов: по-русски, компактно, без пересказа задачи. При ошибке сначала найди причину, затем предложи минимальное исправление.
