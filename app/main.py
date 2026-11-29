from fastapi import FastAPI

from app.routers import books, health, shelf, stats

app = FastAPI(
    title="BookShelf API",
    description="Бэкенд личной книжной полки: поиск книг в Open Library, хранение в PostgreSQL и статистика.",
    version="0.1.0",
)

app.include_router(health.router)
app.include_router(books.router)
app.include_router(shelf.router)
app.include_router(stats.router)
