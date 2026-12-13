from collections.abc import Mapping
from typing import Tuple

from flask import Flask, Response
from flask_cors import CORS
from werkzeug.exceptions import HTTPException
from werkzeug.middleware.proxy_fix import ProxyFix

from config.settings import Config
from app.routes import api_blueprint
from app.utils.rate_limiter import SlidingWindowRateLimiter
from app.utils.response import error_response


def create_app(config_object: object = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if isinstance(config_object, Mapping):
        app.config.from_mapping(config_object)
    elif config_object is not Config:
        app.config.from_object(config_object)

    if str(app.config.get("APP_ENV", "")).strip().lower() == "production":
        app.config["DEBUG"] = False
        app.debug = False

    if app.config.get("TRUST_PROXY_HEADERS"):
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)  # type: ignore[method-assign]

    app.extensions["analyze_rate_limiter"] = SlidingWindowRateLimiter(
        max_requests=int(app.config.get("ANALYZE_RATE_LIMIT_MAX_REQUESTS", 10)),
        window_seconds=int(app.config.get("ANALYZE_RATE_LIMIT_WINDOW_SECONDS", 60)),
    )

    cors_origins = [
        cleaned
        for origin in app.config.get("CORS_ORIGINS", [])
        if isinstance(origin, str)
        for cleaned in [origin.strip().strip("'\"").rstrip("/")]
        if cleaned and cleaned != "*"
    ]
    CORS(
        app,
        resources={
            r"/api/*": {
                "origins": cors_origins,
                "methods": ["GET", "POST", "OPTIONS"],
                "allow_headers": ["Content-Type", "Accept"],
                "expose_headers": ["Content-Disposition"],
            }
        },
    )
    app.register_blueprint(api_blueprint, url_prefix="/api")

    @app.after_request
    def apply_security_headers(response: Response) -> Response:
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error: HTTPException) -> Tuple[Response, int]:
        status_code = error.code or 500
        if status_code == 413:
            message = "Request body exceeds the allowed size."
        elif status_code == 404:
            message = "The requested resource was not found."
        elif status_code == 405:
            message = "The requested method is not allowed."
        else:
            message = "The request could not be completed."
        return error_response(
            message,
            code=f"HTTP_{status_code}",
            status_code=status_code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(_error: Exception) -> Tuple[Response, int]:
        app.logger.exception("Unhandled backend exception")
        return error_response(
            "An unexpected server error occurred.",
            code="INTERNAL_SERVER_ERROR",
            status_code=500,
        )

    return app
