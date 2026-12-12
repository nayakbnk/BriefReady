from typing import Tuple

from flask import Blueprint, Response, current_app, request

from app.services.analysis_service import analyze_project_description
from app.services.llm_errors import LLMServiceError
from app.utils.response import error_response, success_response
from app.validators.request_validator import validate_project_request

analysis_blueprint = Blueprint("analysis", __name__)


@analysis_blueprint.post("/analyze")
def receive_project_request() -> Tuple[Response, int]:
    rate_limiter = current_app.extensions.get("analyze_rate_limiter")
    if rate_limiter is not None:
        client_key = request.remote_addr or "unknown"
        allowed, retry_after = rate_limiter.check(client_key)
        if not allowed:
            response, status_code = error_response(
                "Too many analysis requests. Please wait a moment before trying again.",
                code="RATE_LIMIT_EXCEEDED",
                status_code=429,
            )
            response.headers["Retry-After"] = str(retry_after)
            return response, status_code

    project_description, errors = validate_project_request(
        request.get_data(cache=True),
        is_json=request.is_json,
    )
    if errors:
        return error_response(errors[0]["message"], errors=errors)

    assert project_description is not None
    try:
        analysis = analyze_project_description(project_description, current_app.config)
    except LLMServiceError as error:
        return error_response(
            error.message,
            code=error.code,
            status_code=error.status_code,
        )

    return success_response(
        analysis,
        message="Project request analyzed successfully.",
    )
