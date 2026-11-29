from fastapi import FastAPI

from app.routers import books, health, shelf, stats

# Описания групп эндпоинтов, которые отображаются в заголовках разделов в Swagger UI (/docs)
openapi_tags = [
    {
        "name": "Health",
        "description": "Технические эндпоинты для проверки жизнеспособности сервиса и подключения к PostgreSQL.",
    },
    {
        "name": "Books",
        "description": "Поиск книг во внешнем каталоге Open Library API.",
    },
    {
        "name": "Shelf",
        "description": "Управление личной книжной полкой: добавление, просмотр, фильтрация, обновление и удаление книг.",
    },
    {
        "name": "Stats",
        "description": "Агрегированная статистика по полке (количество по статусам и средняя оценка).",
    },
]

app = FastAPI(
    title="BookShelf API",
    description=(
        "REST API для управления личной книжной полкой. "
        "Позволяет искать книги через Open Library, сохранять их в PostgreSQL "
        "со статусом чтения, оценкой и заметкой, а также получать статистику."
    ),
    version="0.1.0",
    openapi_tags=openapi_tags,
)

app.include_router(health.router)
app.include_router(books.router)
app.include_router(shelf.router)
app.include_router(stats.router)
