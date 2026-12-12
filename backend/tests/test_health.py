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


def test_health_endpoint_does_not_expose_configuration_or_secrets():
    client = create_app(
        {
            "TESTING": True,
            "LLM_PROVIDER": "gemini",
            "LLM_API_KEY": "secret-api-key-value",
            "LLM_MODEL": "gemini-2.5-flash",
        }
    ).test_client()

    response = client.get("/api/health")
    body = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "secret-api-key-value" not in body
    assert "LLM_API_KEY" not in body
    assert "gemini" not in body
