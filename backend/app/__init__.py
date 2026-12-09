from collections.abc import Mapping
from typing import Tuple

from flask import Flask, Response
from flask_cors import CORS
from werkzeug.exceptions import HTTPException

from config.settings import Config
from app.routes import api_blueprint
from app.utils.response import error_response


def create_app(config_object: object = Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if isinstance(config_object, Mapping):
        app.config.from_mapping(config_object)
    elif config_object is not Config:
        app.config.from_object(config_object)

    CORS(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
    )
    app.register_blueprint(api_blueprint, url_prefix="/api")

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
