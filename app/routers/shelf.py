from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Book, BookStatus
from app.schemas import BookCreate, BookRead, BookUpdate

# prefix="/shelf" автоматически добавит /shelf ко всем путям в этом файле
router = APIRouter(prefix="/shelf", tags=["Shelf"])


@router.post(
    "",
    response_model=BookRead,
    status_code=status.HTTP_201_CREATED,  # При создании новой записи по стандарту REST возвращаем код 201
    summary="Добавить книгу на полку",
)
def create_book(payload: BookCreate, db: Session = Depends(get_db)) -> Book:
    # payload.model_dump() превращает Pydantic-объект в обычный словарь {"title": "Dune", ...}
    # Две звёздочки ** распаковывают словарь в аргументы: Book(title="Dune", ...)
    book = Book(**payload.model_dump())
    db.add(book)  # Добавляем новую запись в "корзину" сессии
    db.commit()  # Сохраняем изменения в PostgreSQL
    db.refresh(book)  # Перечитываем строку из БД, чтобы получить сгенерированные id и created_at
    return book


@router.get(
    "",
    response_model=list[BookRead],
    summary="Список книг с фильтром по статусу и пагинацией",
)
def list_books(
    # Query(...) описывает параметры в адресной строке после знака ?, например: /shelf?status=want&limit=10
    # alias="status" нужен, чтобы в URL параметр назывался status, а в Python — status_filter (не перекрывая импорт fastapi.status)
    status_filter: BookStatus | None = Query(
        default=None, alias="status", description="Фильтр по статусу"
    ),
    limit: int = Query(default=20, ge=1, le=100, description="Максимум записей в ответе"),
    offset: int = Query(default=0, ge=0, description="Сколько записей пропустить"),
    db: Session = Depends(get_db),
) -> list[Book]:
    # Собираем SQL-запрос: SELECT * FROM books ORDER BY id DESC
    stmt = select(Book).order_by(Book.id.desc())
    if status_filter is not None:
        # Если передали ?status=..., добавляем условие WHERE status = ...
        stmt = stmt.where(Book.status == status_filter)
    stmt = stmt.limit(limit).offset(offset)

    # db.scalars(stmt).all() выполняет запрос и возвращает список объектов Book
    return list(db.scalars(stmt).all())


@router.get(
    "/{book_id}",
    response_model=BookRead,
    summary="Получить одну книгу по ID",
    responses={404: {"description": "Книга не найдена"}},
)
def get_book(book_id: int, db: Session = Depends(get_db)) -> Book:
    # db.get(Book, book_id) — быстрый поиск по первичному ключу (Primary Key)
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")
    return book


@router.patch(
    "/{book_id}",
    response_model=BookRead,
    summary="Частично обновить книгу (статус, оценку, заметку)",
    responses={404: {"description": "Книга не найдена"}},
)
def update_book(book_id: int, payload: BookUpdate, db: Session = Depends(get_db)) -> Book:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")

    # exclude_unset=True берёт ТОЛЬКО те поля, которые клиент реально передал в запросе.
    # Если клиент прислал только {"rating": 5}, то status и note не затрутся значением None!
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        # setattr(book, "rating", 5) — то же самое, что book.rating = 5, но по имени поля из строки
        setattr(book, field, value)

    db.commit()
    db.refresh(book)
    return book


@router.delete(
    "/{book_id}",
    status_code=status.HTTP_204_NO_CONTENT,  # 204 означает "успешно удалено, тела ответа нет"
    summary="Удалить книгу с полки",
    responses={404: {"description": "Книга не найдена"}},
)
def delete_book(book_id: int, db: Session = Depends(get_db)) -> Response:
    book = db.get(Book, book_id)
    if book is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found")

    db.delete(book)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
