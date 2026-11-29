from fastapi.testclient import TestClient


def test_empty_shelf(client: TestClient) -> None:
    # На новой полке список книг должен быть пустым
    response = client.get("/shelf")
    assert response.status_code == 200
    assert response.json() == []


def test_crud_book_lifecycle(client: TestClient) -> None:
    # 1. Создаём книгу (POST /shelf)
    create_resp = client.post(
        "/shelf",
        json={
            "ol_key": "/works/OL45804W",
            "title": "Dune",
            "author": "Frank Herbert",
            "first_publish_year": 1965,
            "status": "want",
        },
    )
    assert create_resp.status_code == 201
    book = create_resp.json()
    book_id = book["id"]
    assert book["title"] == "Dune"
    assert book["status"] == "want"
    assert book["rating"] is None

    # 2. Получаем созданную книгу по ID (GET /shelf/{id})
    get_resp = client.get(f"/shelf/{book_id}")
    assert get_resp.status_code == 200
    assert get_resp.json()["title"] == "Dune"

    # 3. Частично обновляем книгу (PATCH /shelf/{id})
    patch_resp = client.patch(
        f"/shelf/{book_id}",
        json={"status": "done", "rating": 5, "note": "Шедевр"},
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["status"] == "done"
    assert updated["rating"] == 5
    assert updated["note"] == "Шедевр"

    # 4. Удаляем книгу (DELETE /shelf/{id})
    del_resp = client.delete(f"/shelf/{book_id}")
    assert del_resp.status_code == 204

    # 5. Проверяем, что удалённая книга больше не существует (404 Not Found)
    not_found_resp = client.get(f"/shelf/{book_id}")
    assert not_found_resp.status_code == 404


def test_invalid_rating_returns_422(client: TestClient) -> None:
    # Рейтинг 10 выходит за пределы 1..5 -> Pydantic должен вернуть 422
    response = client.post("/shelf", json={"title": "Bad Book", "rating": 10})
    assert response.status_code == 422


def test_filter_by_status(client: TestClient) -> None:
    client.post("/shelf", json={"title": "Book 1", "status": "want"})
    client.post("/shelf", json={"title": "Book 2", "status": "reading"})
    client.post("/shelf", json={"title": "Book 3", "status": "reading"})

    response = client.get("/shelf", params={"status": "reading"})
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert all(item["status"] == "reading" for item in items)
