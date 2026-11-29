from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Book, BookStatus
from app.schemas import StatsResponse

router = APIRouter(tags=["Stats"])


@router.get(
    "/stats",
    response_model=StatsResponse,
    summary="Статистика по книжной полке",
)
def get_stats(db: Session = Depends(get_db)) -> StatsResponse:
    # 1. Заранее создаём словарь со всеми статусами и нулями: {"want": 0, "reading": 0, "done": 0}.
    # Это нужно, чтобы даже на пустой полке в ответе присутствовали все три ключа, а не пустой словарь {}.
    counts: dict[str, int] = {status.value: 0 for status in BookStatus}

    # 2. Выполняем SQL-запрос с группировкой: SELECT status, COUNT(id) FROM books GROUP BY status
    # В результате получаем список пар, например: [(BookStatus.WANT, 3), (BookStatus.DONE, 1)]
    rows = db.execute(select(Book.status, func.count(Book.id)).group_by(Book.status)).all()
    for status_val, count in rows:
        counts[status_val.value] = count

    # 3. Считаем среднюю оценку в БД: SELECT AVG(rating) FROM books
    # SQL-функция AVG сама игнорирует строки, где rating IS NULL (книги без оценки).
    # Если оценок вообще нет, db.scalar(...) вернёт None.
    avg_rating = db.scalar(select(func.avg(Book.rating)))

    return StatsResponse(
        total=sum(counts.values()),
        by_status=counts,
        # Округляем среднее до 2 знаков после запятой (например, 4.67), если оценки есть
        average_rating=round(float(avg_rating), 2) if avg_rating is not None else None,
    )
