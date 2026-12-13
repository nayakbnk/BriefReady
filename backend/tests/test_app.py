from app import create_app


class AppTestConfig:
    TESTING = True
    DEBUG = False
    CORS_ORIGINS = ["https://briefready.test"]
    MAX_CONTENT_LENGTH = 64 * 1024


def test_application_factory_accepts_mapping_configuration():
    app = create_app({"TESTING": True})

    assert app.testing is True
    assert app.config["MAX_CONTENT_LENGTH"] == 256 * 1024


def test_production_mode_disables_debug_even_if_configured():
    app = create_app({"TESTING": True, "APP_ENV": "production", "DEBUG": True})

    assert app.config["DEBUG"] is False
    assert app.debug is False


def test_application_factory_applies_config_and_registers_cors():
    app = create_app(
        {
            "TESTING": True,
            "DEBUG": False,
            "CORS_ORIGINS": ["https://briefready.test/"],
            "MAX_CONTENT_LENGTH": 64 * 1024,
        }
    )

    response = app.test_client().get(
        "/api/health",
        headers={"Origin": "https://briefready.test"},
    )

    assert app.testing is True
    assert response.status_code == 200
    assert response.headers["Access-Control-Allow-Origin"] == "https://briefready.test"
    assert "Content-Disposition" in response.headers.get(
        "Access-Control-Expose-Headers", ""
    )


def test_application_returns_safe_json_for_unhandled_errors():
    app = create_app(AppTestConfig)

    @app.get("/api/test-error")
    def raise_test_error():
        raise RuntimeError("private implementation detail")

    response = app.test_client().get("/api/test-error")
    payload = response.get_json()

    assert response.status_code == 500
    assert payload == {
        "success": False,
        "message": "An unexpected server error occurred.",
        "errors": [
            {
                "code": "INTERNAL_SERVER_ERROR",
                "message": "An unexpected server error occurred.",
            }
        ],
    }
    assert "private implementation detail" not in response.get_data(as_text=True)


def test_application_returns_json_when_request_size_limit_is_exceeded():
    app = create_app(AppTestConfig)
    oversized_description = "a" * (64 * 1024)

    response = app.test_client().post(
        "/api/analyze",
        json={"projectDescription": oversized_description},
    )

    assert response.status_code == 413
    assert response.get_json()["errors"][0]["code"] == "HTTP_413"


def test_cors_normalizes_origins_blocks_wildcards_and_handles_preflight():
    from config.settings import parse_cors_origins

    parsed = parse_cors_origins(
        ' "https://brief-ready-eta.vercel.app/", * ; http://localhost:5173 '
    )
    assert parsed == ["https://brief-ready-eta.vercel.app", "http://localhost:5173"]

    app = create_app(
        {
            "TESTING": True,
            "CORS_ORIGINS": [
                '"https://brief-ready-eta.vercel.app/"',
                "*",
            ],
        }
    )
    client = app.test_client()

    preflight = client.options(
        "/api/analyze",
        headers={
            "Origin": "https://brief-ready-eta.vercel.app",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "Content-Type, Accept",
        },
    )
    assert preflight.status_code == 200
    assert (
        preflight.headers["Access-Control-Allow-Origin"]
        == "https://brief-ready-eta.vercel.app"
    )
    assert "POST" in preflight.headers.get("Access-Control-Allow-Methods", "")

    unlisted = client.get(
        "/api/health",
        headers={"Origin": "https://unlisted-preview.vercel.app"},
    )
    assert unlisted.status_code == 200
    assert "Access-Control-Allow-Origin" not in unlisted.headers
