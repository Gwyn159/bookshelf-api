from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import BookStatus


# 1. Схема для добавления новой книги (POST /shelf)
class BookCreate(BaseModel):
    ol_key: str | None = Field(
        default=None,
        max_length=64,
        description="Уникальный ключ произведения в Open Library (например, /works/OL45804W)",
        examples=["/works/OL45804W"],
    )
    title: str = Field(
        min_length=1,
        max_length=255,
        description="Название книги",
        examples=["Dune"],
    )
    author: str | None = Field(
        default=None,
        max_length=255,
        description="Автор книги",
        examples=["Frank Herbert"],
    )
    first_publish_year: int | None = Field(
        default=None,
        ge=0,
        le=2100,
        description="Год первой публикации",
        examples=[1965],
    )
    status: BookStatus = Field(
        default=BookStatus.WANT,
        description="Статус чтения: want (хочу прочитать), reading (читаю), done (прочитано)",
        examples=[BookStatus.WANT],
    )
    rating: int | None = Field(
        default=None,
        ge=1,
        le=5,
        description="Личная оценка книги от 1 до 5",
        examples=[5],
    )
    note: str | None = Field(
        default=None,
        description="Личная заметка или отзыв о книге",
        examples=["Классика научной фантастики"],
    )


# 2. Схема для частичного обновления (PATCH /shelf/{id})
class BookUpdate(BaseModel):
    status: BookStatus | None = Field(
        default=None,
        description="Новый статус чтения (want | reading | done)",
        examples=[BookStatus.DONE],
    )
    rating: int | None = Field(
        default=None,
        ge=1,
        le=5,
        description="Новая оценка от 1 до 5",
        examples=[5],
    )
    note: str | None = Field(
        default=None,
        description="Обновлённая заметка о книге",
        examples=["Перечитал в этом году — всё так же отлично"],
    )


# 3. Схема ответа с данными книги (GET /shelf, POST /shelf, PATCH /shelf/{id})
class BookRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int = Field(description="Внутренний ID записи в базе данных", examples=[1])
    ol_key: str | None = Field(
        description="Ключ книги в Open Library", examples=["/works/OL45804W"]
    )
    title: str = Field(description="Название книги", examples=["Dune"])
    author: str | None = Field(description="Автор книги", examples=["Frank Herbert"])
    first_publish_year: int | None = Field(description="Год первой публикации", examples=[1965])
    status: BookStatus = Field(description="Текущий статус чтения", examples=[BookStatus.WANT])
    rating: int | None = Field(description="Оценка от 1 до 5", examples=[5])
    note: str | None = Field(
        description="Заметка о книге", examples=["Классика научной фантастики"]
    )
    created_at: datetime = Field(description="Дата и время добавления на полку (UTC)")
    updated_at: datetime = Field(description="Дата и время последнего изменения (UTC)")


# 4. Схема ответа для статистики (GET /stats)
class StatsResponse(BaseModel):
    total: int = Field(description="Общее количество книг на полке", examples=[12])
    by_status: dict[str, int] = Field(
        description="Количество книг в разрезе каждого статуса",
        examples=[{"want": 5, "reading": 2, "done": 5}],
    )
    average_rating: float | None = Field(
        description="Средняя оценка по всем оценённым книгам (округлено до 2 знаков)",
        examples=[4.6],
    )


# 5. Схема одной найденной книги из Open Library (GET /books/search)
class SearchBookItem(BaseModel):
    title: str = Field(description="Название найденной книги", examples=["Dune"])
    author: str | None = Field(description="Первый указанный автор", examples=["Frank Herbert"])
    year: int | None = Field(description="Год первой публикации", examples=[1965])
    ol_key: str | None = Field(
        description="Ключ произведения в Open Library", examples=["/works/OL45804W"]
    )
    cover_id: int | None = Field(
        description="ID обложки в Open Library (для формирования ссылки на картинку)",
        examples=[12345],
    )
