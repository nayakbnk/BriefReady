from typing import Tuple

from flask import Blueprint, Response

from app.utils.response import success_response

health_blueprint = Blueprint("health", __name__)


@health_blueprint.get("/health")
def get_health() -> Tuple[Response, int]:
    return success_response(
        {"status": "ok"},
        message="API is running.",
    )
