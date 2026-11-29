import httpx
from fastapi import HTTPException, status

from app.config import settings
from app.schemas import SearchBookItem


def search_books(query: str, limit: int = 10) -> list[SearchBookItem]:
    # Собираем URL, убирая лишний слэш в конце адреса из настроек, если он там есть
    url = f"{settings.openlibrary_base_url.rstrip('/')}/search.json"
    params = {"q": query, "limit": limit}

    try:
        # Делаем синхронный GET-запрос во внешний интернет с жёстким лимитом времени (timeout)
        response = httpx.get(url, params=params, timeout=settings.openlibrary_timeout)
        # Если Open Library ответил кодом ошибки (4xx или 5xx), выбросится исключение HTTPStatusError
        response.raise_for_status()
    except httpx.TimeoutException as exc:
        # Сработал таймаут ожидания -> возвращаем клиенту 504 Gateway Timeout
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Open Library request timed out",
        ) from exc
    except httpx.HTTPError as exc:
        # Любая другая сетевая проблема или код 500 от внешнего API -> возвращаем 502 Bad Gateway
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Open Library service error",
        ) from exc

    data = response.json()
    docs = data.get("docs", [])

    results: list[SearchBookItem] = []
    for doc in docs:
        # В Open Library авторы приходят списком строк ["Frank Herbert", ...].
        # Берём первого автора, если список не пустой, иначе ставим None.
        authors = doc.get("author_name") or []
        first_author = authors[0] if authors else None

        results.append(
            SearchBookItem(
                title=doc.get("title") or "Untitled",
                author=first_author,
                year=doc.get("first_publish_year"),
                ol_key=doc.get("key"),
                cover_id=doc.get("cover_i"),
            )
        )

    return results
