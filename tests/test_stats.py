from fastapi.testclient import TestClient


def test_stats_empty(client: TestClient) -> None:
    response = client.get("/stats")
    assert response.status_code == 200
    assert response.json() == {
        "total": 0,
        "by_status": {"want": 0, "reading": 0, "done": 0},
        "average_rating": None,
    }


def test_stats_with_books(client: TestClient) -> None:
    client.post("/shelf", json={"title": "B1", "status": "done", "rating": 5})
    client.post("/shelf", json={"title": "B2", "status": "done", "rating": 4})
    client.post(
        "/shelf", json={"title": "B3", "status": "want"}
    )  # Книга без оценки не должна портить среднее

    response = client.get("/stats")
    assert response.status_code == 200
    assert response.json() == {
        "total": 3,
        "by_status": {"want": 1, "reading": 0, "done": 2},
        "average_rating": 4.5,
    }
