from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import BookStatus


# 1. Схема для добавления новой книги (POST /shelf) — то, что присылает клиент
class BookCreate(BaseModel):
    # Field(...) задаёт правила проверки и примеры для красивой документации Swagger
    ol_key: str | None = Field(default=None, max_length=64, examples=["/works/OL45804W"])
    title: str = Field(min_length=1, max_length=255, examples=["Dune"])
    author: str | None = Field(default=None, max_length=255, examples=["Frank Herbert"])
    first_publish_year: int | None = Field(default=None, ge=0, le=2100, examples=[1965])
    status: BookStatus = Field(default=BookStatus.WANT, examples=[BookStatus.WANT])
    # ge=1 (greater or equal — >= 1), le=5 (less or equal — <= 5)
    rating: int | None = Field(default=None, ge=1, le=5, examples=[5])
    note: str | None = Field(default=None, examples=["Классика научной фантастики"])


# 2. Схема для частичного обновления (PATCH /shelf/{id}) — все поля необязательны
class BookUpdate(BaseModel):
    status: BookStatus | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    note: str | None = None


# 3. Схема для ответа сервера — то, что мы отдаём клиенту в JSON
class BookRead(BaseModel):
    # from_attributes=True разрешает Pydantic читать поля прямо из ORM-объекта SQLAlchemy (book.title и т.д.)
    model_config = ConfigDict(from_attributes=True)

    id: int
    ol_key: str | None
    title: str
    author: str | None
    first_publish_year: int | None
    status: BookStatus
    rating: int | None
    note: str | None
    created_at: datetime
    updated_at: datetime


# 4. Схема для статистики (GET /stats)
class StatsResponse(BaseModel):
    total: int
    by_status: dict[str, int]
    average_rating: float | None


# 5. Схема одной найденной книги из Open Library (GET /books/search)
class SearchBookItem(BaseModel):
    title: str
    author: str | None
    year: int | None
    ol_key: str | None
    cover_id: int | None
