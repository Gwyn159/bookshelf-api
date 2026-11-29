# BookShelf API — план реализации (блоки А и Б)

Среда: **macOS** (разработка, Jenkins, сборка) + **Windows PC без виртуалок** (деплой). Репозиторий на **GitHub**, CI/CD на **Jenkins**, реестр образов **GHCR**, зависимости через **uv**.

## 1. Идея

**Личная книжная полка.** Ищешь книгу через сторонний API Open Library, сохраняешь на полку в PostgreSQL со статусом, оценкой и заметкой, получаешь статистику.

Критерии полезности из задания закрыты все три:
- вход → обработка → результат (поиск, фильтры, статистика);
- сторонний API (Open Library Search, ключ не нужен);
- хранение и выдача данных (PostgreSQL).

Для блока В идея тоже удобна: Redis-кэш для поиска, WireMock вместо Open Library (адрес API берётся из env), POST для записи в БД под JMeter. Фронтенда и авторизации в v1 нет.

## 2. Стек

| Что | Чем |
|---|---|
| Язык / фреймворк | Python 3.12, FastAPI (sync-эндпоинты) |
| Менеджер пакетов | uv (`pyproject.toml` + `uv.lock`) |
| БД / ORM / миграции | PostgreSQL 16, SQLAlchemy 2.0 (psycopg 3), Alembic |
| HTTP-клиент | httpx (sync) |
| Конфиг | pydantic-settings |
| Тесты / линтер | pytest, respx, ruff |
| Метрики | prometheus-fastapi-instrumentator |
| Контейнеры | Docker, docker-compose |
| CI/CD | Jenkins (Declarative Pipeline) |
| Реестр образов | GitHub Container Registry (GHCR) |
| Мониторинг | Prometheus + Grafana |

Шаблоны не используются: всё пишется самостоятельно. В отчёте источниками указываются только официальные документации.

## 3. Две машины (Б2)

| | Mac | Windows PC |
|---|---|---|
| Роль | разработка, **Jenkins controller**, узел `build` | узел `deploy`, на нём работает приложение |
| ПО | Homebrew, uv, Docker Desktop, Java, Jenkins | Docker Desktop (Linux-контейнеры), Git, Java |
| Что запускается | lint, test, сборка и push образа | pull образа из GHCR, `docker compose up`, smoke |
| Подключение | — | inbound-agent: сам подключается к Jenkins по WebSocket |

Как это закрывает требования:
- **Б2:** сборка на Mac, деплой на Windows PC — разные машины.
- **Docker на Windows:** Docker Desktop использует WSL2 внутри. Это не отдельная виртуалка, настраивать её не нужно, но в BIOS/Windows должна быть включена виртуализация.
- **Сеть:** обе машины в одной локальной сети (Wi-Fi/Ethernet). Windows подключается к `http://<IP-Mac>:8080`. Входящих портов на Windows для агента открывать не надо. Для доступа к приложению с Mac нужны правила Windows Firewall на порты 8000 (app), 3000 (Grafana), 9090 (Prometheus).
- **Архитектура образа:** Mac на Apple Silicon — `arm64`, Windows PC почти наверняка `amd64`. Образ собирается явно под `linux/amd64` (`docker buildx build --platform linux/amd64`). Проверь архитектуру Windows: `docker version` → строка `OS/Arch`.
- **Агент Windows запускай не как службу, а в сессии пользователя.** Docker Desktop работает только в пользовательской сессии. Автозапуск при входе: Планировщик заданий.
- **Webhook GitHub → Jenkins** не дойдёт до Jenkins в локальной сети. Варианты: опрос репозитория (Poll SCM), кнопка «Build Now», либо туннель (ngrok / Cloudflare Tunnel). Для курсовой хватает Poll SCM.
- Mac не должен засыпать во время защиты (`caffeinate`, настройки энергосбережения).

## 4. API

| Метод | Путь | Что делает |
|---|---|---|
| GET | `/health` | liveness: `{"status":"ok"}` |
| GET | `/health/ready` | readiness: проверка БД (`SELECT 1`), иначе 503 |
| GET | `/books/search?q=&limit=` | поиск в Open Library, ответ упрощается до `title, author, year, ol_key, cover_id` |
| POST | `/shelf` | добавить книгу на полку |
| GET | `/shelf?status=&limit=&offset=` | список с фильтром и пагинацией |
| GET | `/shelf/{id}` | одна книга |
| PATCH | `/shelf/{id}` | изменить статус / оценку / заметку |
| DELETE | `/shelf/{id}` | удалить |
| GET | `/stats` | количество книг по статусам, средняя оценка (агрегация в БД) |
| GET | `/metrics` | метрики для Prometheus |

Модель `Book`: `id`, `ol_key` (nullable, без unique), `title`, `author`, `first_publish_year`, `status` (`want|reading|done`), `rating` (1–5, nullable), `note`, `created_at`, `updated_at`.

Ошибки: внешний API недоступен → 502, таймаут → 504, нет книги → 404, невалидные данные → 422.

## 5. Архитектура

```
Клиент ──► FastAPI (app) ──► PostgreSQL
              │
              └──► Open Library API (внешний)

Prometheus ──scrape /metrics──► app
Grafana ──► Prometheus

CI/CD:
git push ► GitHub ◄─poll── Jenkins controller (Mac)
                              │
        узел build (Mac):  lint → test → build amd64 ──push──► GHCR
                              │
        узел deploy (Windows PC): ◄──pull── GHCR
            deploy: docker compose up -d (app + db + prometheus + grafana)
            smoke:  curl /health
```

## 6. Структура репозитория

```
bookshelf-api/
├── app/
│   ├── main.py  config.py  db.py  models.py  schemas.py
│   ├── routers/    health.py  books.py  shelf.py  stats.py
│   └── services/   openlibrary.py
├── alembic/  (env.py, versions/)    alembic.ini
├── tests/      conftest.py  test_health.py  test_shelf.py  test_stats.py  test_search.py
├── monitoring/
│   ├── prometheus/prometheus.yml
│   └── grafana/  provisioning/{datasources,dashboards}/  dashboards/bookshelf.json
├── scripts/    deploy.ps1  smoke.ps1       # выполняются на Windows-агенте
├── docs/       схема, скриншоты для отчёта
├── Dockerfile  .dockerignore  docker-compose.yml
├── Jenkinsfile
├── pyproject.toml  uv.lock  .python-version
├── .env.example  .gitignore  .gitattributes
├── AGENTS.md  README.md
```

`.gitattributes` с `* text=auto eol=lf` нужен, чтобы файлы, редактируемые и клонируемые на Windows, не получили CRLF (иначе ломаются shell-скрипты внутри Linux-контейнеров).

## 7. Переменные окружения (`.env.example`)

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

`OPENLIBRARY_BASE_URL` в env нужен сразу: в блоке В на него подставится WireMock.

---

## 8. Этапы

Обозначения: 📚 = **спроси у ИИ документацию/объяснение, прежде чем писать**; ✍️ = пишешь сам; 🔍 = ревью после написания.

### Этап 0. Репозиторий и каркас (А1, А5)
- ✍️ Создать репозиторий на GitHub, клонировать на Mac.
- ✍️ `uv init`, зафиксировать Python 3.12 (`.python-version`), `uv add fastapi ...`, `uv add --dev pytest ruff respx`. `uv.lock` коммитится.
- ✍️ `.gitignore` (`.env`, `.venv`, `__pycache__`, кэши), `.gitattributes`, `.env.example`.
- 📚 0.1 pydantic-settings и `.env`. 📚 0.2 uv: проект, `pyproject.toml`, `uv.lock`, `uv sync --frozen`, dev-зависимости, `uv run`.
- **Готово, когда:** `git status` не показывает `.env`; `uv sync` на чистом клоне работает; первый коммит запушен.

### Этап 1. Приложение (А2)
- 📚 1.1 SQLAlchemy 2.0, 📚 1.2 Alembic, 📚 1.3 Pydantic-схемы, 📚 1.4 httpx + Open Library, 📚 1.5 роутеры FastAPI, 📚 1.6 агрегация для `/stats`.
- ✍️ Порядок: `config.py` → `db.py` → `models.py` → миграция → `schemas.py` → `/health` → `shelf` CRUD → `stats` → клиент Open Library → `books/search`.
- Локальная БД на этом этапе: контейнер Postgres через `docker run` или временный compose.
- **Готово, когда:** все эндпоинты из §4 работают локально, миграции применяются на чистой БД. 🔍 1.7 ревью.

### Этап 2. Линтер и тесты (подготовка к Б3)
- 📚 2.1 pytest + TestClient + подмена БД, 📚 2.2 мок внешнего API (respx), 📚 2.3 ruff.
- ✍️ Минимум тестов: пустая полка; создание → получение → PATCH → DELETE; невалидный рейтинг (422); 404; фильтр по статусу; `/stats`; поиск с замоканным ответом; ошибка внешнего API (502).
- **Готово, когда:** локально проходят `uv run ruff check .`, `uv run ruff format --check .`, `uv run pytest`.

### Этап 3. Docker и compose (А3, часть Б5)
- 📚 3.1 Dockerfile с uv, 📚 3.2 compose, 📚 3.3 healthcheck и `service_healthy`, 📚 3.4 миграции при старте.
- ✍️ Сервисы `app` и `db`; у `app` `image: ${APP_IMAGE}` + `build: .`; именованный volume для БД; healthcheck `db` (`pg_isready`) и `app` (запрос к `/health` без curl); `app.depends_on.db.condition: service_healthy`; `.dockerignore`.
- Multi-stage и непривилегированный пользователь допустимы сразу (нужны для В1), для Б не обязательны.
- **Готово, когда:** `docker compose up -d --build` с нуля даёт `healthy` у обоих сервисов; `docker compose down -v && up` не ломается. 🛠 3.5 если контейнер не стартует.

### Этап 4. Swagger / OpenAPI (А4)
- 📚 4.1 метаданные OpenAPI в FastAPI.
- ✍️ `title/description/version`, `tags`, `summary`, `response_model`, `responses` для 404/502/504, `Field(description, examples)`.
- **Готово, когда:** `/docs` читаем без догадок. **Блок А закончен** (чек-лист в §9).

### Этап 5. Мониторинг (Б6)
- 📚 5.1 instrumentator, 📚 5.2 prometheus.yml, 📚 5.3 Grafana provisioning, 📚 5.4 PromQL, 📚 5.5 совместимость готового дашборда.
- ✍️ Подключить instrumentator (исключить `/metrics`, `/health`), добавить `prometheus` и `grafana` в compose, provisioning datasource и дашборда из JSON.
- ✍️ Дашборд: RPS, доля 5xx, p95 латентности по хэндлерам, запросы в обработке. Готовый дашборд 16110 сначала проверь на совместимость по именам метрик; если не совпадают, собери свой и экспортируй в JSON.
- **Готово, когда:** Prometheus → Status → Targets: `app` UP; Grafana после `up` сама показывает дашборд с данными от твоих `curl`-запросов.

### Этап 6. Инфраструктура Jenkins (Б1, Б2, Б4)
- 📚 6.1 Jenkins на macOS, 📚 6.2 inbound-agent на Windows, 📚 6.3 Jenkins Credentials, 📚 6.4 GHCR.
- ✍️ **Mac:** установить Java и Jenkins (например через Homebrew, способ и версию Java уточни в документации Jenkins), пройти первичную настройку, поставить плагины (Pipeline, Git, Credentials Binding). Узлу Built-In назначить метку `build`. Убедиться, что Jenkins видит `uv` и `docker`: у сервиса Jenkins урезанный `PATH` (на Apple Silicon Homebrew лежит в `/opt/homebrew/bin`), его нужно прописать в `environment` пайплайна или в настройках узла.
- ✍️ **Windows:** установить Docker Desktop (режим Linux-контейнеров), Git, Java. Проверить `docker version`, `docker compose version`. Создать `C:\bookshelf`. Правила Firewall на 8000/3000/9090.
- ✍️ **Узел `deploy`:** в Jenkins создать узел (метка `deploy`, тип inbound), на Windows запустить агент с WebSocket в пользовательской сессии (команду даёт страница узла), добавить автозапуск при входе.
- ✍️ **GHCR:** два Personal Access Token: на Mac `write:packages`, на Windows `read:packages`. Либо сделать пакет публичным и не логиниться при pull (но push токен нужен всё равно).
- ✍️ **Credentials в Jenkins:** токен GHCR (push), токен GHCR (pull), `POSTGRES_PASSWORD`, `GRAFANA_ADMIN_PASSWORD` как Secret text.
- ✍️ **Job:** Pipeline script from SCM (репозиторий GitHub, `Jenkinsfile`), триггер Poll SCM.
- **Готово, когда:** узел `deploy` online; тестовый pipeline с `agent { label 'deploy' }` выводит `docker ps` с Windows.

### Этап 7. Jenkinsfile (Б1, Б3, Б4, Б5)
- 📚 7.1 синтаксис Declarative Pipeline, 📚 7.2 сборка и push образа под amd64, 📚 7.3 PowerShell на Windows-агенте, 📚 7.4 smoke-проверка.
- ✍️ Стадии: `Lint` → `Test` → `Build & Push` → `Deploy` → `Smoke`.
  - `Lint`, `Test` (`agent { label 'build' }`): `uv sync --frozen`, `uv run ruff ...`, `uv run pytest`. Падение останавливает пайплайн.
  - `Build & Push` (`build`): `docker login ghcr.io` через credentials и `--password-stdin`, `docker buildx build --platform linux/amd64`, теги: короткий SHA коммита и `latest`, `--push`.
  - `Deploy` (`deploy`): `withCredentials` → `scripts/deploy.ps1`: `docker login` (pull-токен), копирование `docker-compose.yml` и `monitoring/` в `C:\bookshelf`, `APP_IMAGE=ghcr.io/<owner>/bookshelf-api:<sha>`, `docker compose pull`, `docker compose up -d --no-build`. Секреты передавай переменными окружения процесса (`docker compose` подставляет их в `${...}`), чтобы они не лежали на диске. Если всё же пишешь `.env`, сохраняй UTF-8 **без BOM**.
  - `Smoke` (`deploy`): `scripts/smoke.ps1`: `curl.exe -fsS --retry 10 --retry-delay 3 --retry-connrefused http://localhost:8000/health` (именно `curl.exe`, не алиас `curl`), затем `/health/ready`.
  - `post { failure }`: вывести `docker compose logs --tail=100` для диагностики.
- Секреты не печатать в лог (никаких `echo` значений).
- **Готово, когда:** зелёный пайплайн; приложение, Prometheus и Grafana открываются с Mac по IP Windows PC.

### Этап 8. Проверка и подготовка к защите
- ✍️ Сломай тест → пайплайн должен остановиться до `Build`.
- ✍️ Сделай небольшое изменение (например, новое поле в `/stats`) и проведи его через пайплайн до деплоя: возможный вопрос на защите.
- ✍️ Скриншоты для отчёта: зелёный пайплайн (Stage View), страница узлов Jenkins (`build` и `deploy`), `docker ps` с `healthy` на Windows, пакет в GHCR, Swagger, Prometheus Targets, Grafana.
- 🔍 8.1 итоговое ревью по чек-листу, 🔍 8.2 репетиция вопросов преподавателя, 🔍 8.3 типовые задания на защите.

---

## 9. Чек-лист требований

| Треб. | Что проверяется | Этап |
|---|---|---|
| А1 | Репозиторий GitHub | 0 |
| А2 | PostgreSQL | 1 |
| А3 | Все сервисы в Docker, `docker-compose.yml` | 3 |
| А4 | Swagger UI с описанием методов | 4 |
| А5 | `.env` в `.gitignore`, есть `.env.example`, нет секретов в истории | 0, 3 |
| Б1 | Jenkins (репозиторий на GitHub) | 6, 7 |
| Б2 | Build на Mac, deploy на Windows PC | 6 |
| Б3 | lint → test → build → deploy, падение тестов стопорит пайплайн | 7 |
| Б4 | Секреты только через Jenkins Credentials | 6, 7 |
| Б5 | healthcheck + `service_healthy` + smoke после деплоя | 3, 7 |
| Б6 | Prometheus + Grafana, дашборд показывает метрики сервиса | 5 |

Если секрет случайно попал в коммит, недостаточно удалить его следующим коммитом: смени секрет, историю чисти отдельно.

## 10. Частые ловушки

- `localhost` внутри контейнера — сам контейнер. Хост БД — имя сервиса `db`.
- В `python:slim` нет `curl`: healthcheck через `python` + `urllib`.
- `depends_on` без `condition: service_healthy` не ждёт готовности БД.
- Образ, собранный на Apple Silicon без `--platform linux/amd64`, на Windows PC не запустится или будет работать через эмуляцию.
- В PowerShell native-команда может упасть, а шаг Jenkins останется зелёным: проверяй `$LASTEXITCODE` и завершай `exit $LASTEXITCODE`.
- `.env`, записанный PowerShell 5 в UTF-8 с BOM или UTF-16, ломает чтение переменных.
- Jenkins как сервис на Mac не видит твой `PATH` (uv, docker, brew).
- Docker Desktop на Windows должен быть запущен, а агент `deploy` — подключён, иначе стадии `Deploy`/`Smoke` будут висеть в очереди.
- Bind-mount конфигов Prometheus/Grafana: пути должны быть стабильными, поэтому копируй их в `C:\bookshelf`, а не монтируй из рабочей папки job'а.
- Сначала убедись, что всё работает вручную на Windows (`docker compose up`), потом автоматизируй.
- Не показывай секреты и `.env` на скриншотах.
