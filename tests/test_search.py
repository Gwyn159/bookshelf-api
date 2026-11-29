import httpx
import respx
from fastapi.testclient import TestClient

from app.config import settings


# Декоратор @respx.mock перехватывает все исходящие запросы httpx внутри этого теста
@respx.mock
def test_search_books_success(client: TestClient) -> None:
    url = f"{settings.openlibrary_base_url.rstrip('/')}/search.json"
    # Настраиваем перехватчик: при GET-запросе на url вернуть заранее заготовленный JSON
    respx.get(url).mock(
        return_value=httpx.Response(
            200,
            json={
                "docs": [
                    {
                        "title": "Dune",
                        "author_name": ["Frank Herbert"],
                        "first_publish_year": 1965,
                        "key": "/works/OL45804W",
                        "cover_i": 12345,
                    }
                ]
            },
        )
    )

    response = client.get("/books/search", params={"q": "Dune", "limit": 5})
    assert response.status_code == 200
    assert response.json() == [
        {
            "title": "Dune",
            "author": "Frank Herbert",
            "year": 1965,
            "ol_key": "/works/OL45804W",
            "cover_id": 12345,
        }
    ]


@respx.mock
def test_search_books_upstream_error_returns_502(client: TestClient) -> None:
    url = f"{settings.openlibrary_base_url.rstrip('/')}/search.json"
    # Имитируем ошибку 500 на стороне Open Library -> наш API должен вернуть 502
    respx.get(url).mock(return_value=httpx.Response(500))

    response = client.get("/books/search", params={"q": "Dune"})
    assert response.status_code == 502


@respx.mock
def test_search_books_timeout_returns_504(client: TestClient) -> None:
    url = f"{settings.openlibrary_base_url.rstrip('/')}/search.json"
    # Имитируем зависание внешнего сервиса -> наш API должен вернуть 504
    respx.get(url).mock(side_effect=httpx.TimeoutException("Timeout"))

    response = client.get("/books/search", params={"q": "Dune"})
    assert response.status_code == 504
