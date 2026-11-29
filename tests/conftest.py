from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base, get_db
from app.main import app

# Создаём движок для базы SQLite прямо в оперативной памяти (:memory:).
# check_same_thread=False разрешает обращаться к этой базе из разных потоков (нужно для TestClient).
# StaticPool удерживает одно соединение в памяти, чтобы таблица не исчезла между запросами внутри одного теста.
SQLALCHEMY_TEST_URL = "sqlite:///:memory:"
engine = create_engine(
    SQLALCHEMY_TEST_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


# Фикстура запускается заново перед КАЖДЫМ тестом
@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    # 1. Создаём таблицу books в чистой базе в памяти
    Base.metadata.create_all(bind=engine)
    session = TestingSessionLocal()
    try:
        yield session  # Передаём сессию в тест
    finally:
        session.close()
        # 2. После завершения теста удаляем таблицы, чтобы следующий тест начался с чистого листа
        Base.metadata.drop_all(bind=engine)


# Фикстура тестового HTTP-клиента (имитирует запросы браузера/curl без запуска uvicorn)
@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    # Функция-подмена: вместо PostgreSQL отдаёт нашу временную сессию SQLite
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    # Говорим FastAPI: везде, где в роутерах написано Depends(get_db), используй override_get_db
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    # Убираем подмену после окончания теста
    app.dependency_overrides.clear()
