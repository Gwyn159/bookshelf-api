from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db import get_db

# tags=["Health"] сгруппирует эти два метода в отдельный блок в Swagger UI
router = APIRouter(tags=["Health"])


@router.get("/health", summary="Проверка работы сервиса (liveness)")
def health() -> dict[str, str]:
    # Если FastAPI смог выполнить эту функцию и вернуть JSON — сам процесс Python жив
    return {"status": "ok"}


@router.get(
    "/health/ready",
    summary="Проверка готовности сервиса и БД (readiness)",
    responses={503: {"description": "База данных недоступна"}},
)
def health_ready(db: Session = Depends(get_db)) -> dict[str, str]:
    # Depends(get_db) говорит FastAPI: перед запуском функции открой сессию БД и передай её в переменную db
    try:
        # text("SELECT 1") — самый лёгкий SQL-запрос для проверки, что PostgreSQL отвечает
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        # Если база упала или неверный пароль, отдаём HTTP 503 (Service Unavailable)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database is not ready",
        ) from exc
    return {"status": "ready"}
