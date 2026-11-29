from datetime import datetime
from enum import StrEnum

from sqlalchemy import CheckConstraint, DateTime, Enum, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


# StrEnum — это список строго разрешённых строковых значений (перечисление).
# Если попытаться записать status="abracadabra", Python и БД не дадут этого сделать.
class BookStatus(StrEnum):
    WANT = "want"
    READING = "reading"
    DONE = "done"


class Book(Base):
    __tablename__ = "books"  # Имя таблицы в PostgreSQL

    # Дополнительные правила на уровне всей таблицы:
    __table_args__ = (
        # CheckConstraint — правило проверки в самой БД: рейтинг либо пустой (NULL), либо от 1 до 5.
        CheckConstraint(
            "rating IS NULL OR (rating >= 1 AND rating <= 5)", name="ck_books_rating_range"
        ),
    )

    # Синтаксис SQLAlchemy 2.0:
    # Слева (Mapped[...]) — тип для Python (подсказки редактора кода).
    # Справа (mapped_column(...)) — реальный тип колонки в PostgreSQL.

    # primary_key=True — уникальный номер книги (1, 2, 3...), база назначает его сама
    id: Mapped[int] = mapped_column(Integer, primary_key=True)

    # int | None означает "число или пусто (None)", в БД это nullable=True
    ol_key: Mapped[str | None] = mapped_column(String(64), nullable=True)

    # nullable=False — обязательное поле, книгу без названия создать нельзя
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    author: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_publish_year: Mapped[int | None] = mapped_column(Integer, nullable=True)

    # Колонка со статусом. values_callable заставляет брать значения ("want"), а не имена ("WANT")
    status: Mapped[BookStatus] = mapped_column(
        Enum(BookStatus, name="book_status", values_callable=lambda obj: [e.value for e in obj]),
        nullable=False,
        default=BookStatus.WANT,  # Если статус не передали, по умолчанию ставим "want"
    )

    rating: Mapped[int | None] = mapped_column(Integer, nullable=True)
    note: Mapped[str | None] = mapped_column(
        Text, nullable=True
    )  # Text — текст без ограничения длины

    # Даты создания и обновления записи.
    # server_default=func.now() — сам сервер PostgreSQL подставит текущее время при создании строки.
    # onupdate=func.now() — при любом изменении строки время обновится автоматически.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
