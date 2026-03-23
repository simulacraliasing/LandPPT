from fastapi.testclient import TestClient

from landppt.main import app


def test_register_page_is_public():
    with TestClient(app) as client:
        response = client.get("/auth/register")

    assert response.status_code == 200


def test_send_code_endpoint_rejects_invalid_domain():
    with TestClient(app) as client:
        response = client.post(
            "/api/auth/register/send-code",
            json={"email": "user@example.com"},
        )

    assert response.status_code == 400
