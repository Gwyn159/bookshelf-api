from fastapi import APIRouter, Query

from app.schemas import SearchBookItem
from app.services.openlibrary import search_books

router = APIRouter(prefix="/books", tags=["Books"])


@router.get(
    "/search",
    response_model=list[SearchBookItem],
    summary="Поиск книг через Open Library API",
    responses={
        502: {"description": "Ошибка внешнего сервиса Open Library"},
        504: {"description": "Таймаут запроса к Open Library"},
    },
)
def search(
    q: str = Query(min_length=1, description="Поисковый запрос (название или автор)"),
    limit: int = Query(default=10, ge=1, le=50, description="Количество результатов"),
) -> list[SearchBookItem]:
    # Вся логика запроса во внешний API спрятана внутри search_books
    return search_books(query=q, limit=limit)
