from app import create_app


def test_health_endpoint_returns_standard_success_response():
    client = create_app().test_client()

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.get_json() == {
        "success": True,
        "message": "API is running.",
        "data": {"status": "ok"},
    }
