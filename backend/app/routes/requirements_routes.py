from typing import Tuple

from flask import Blueprint, Response, request

from app.services.requirement_resolution_service import (
    ResolutionInputError,
    resolve_requirement_or_decision,
)
from app.utils.response import error_response, success_response
from app.validators.request_validator import validate_requirement_resolution_request

requirements_blueprint = Blueprint("requirements", __name__)


@requirements_blueprint.post("/requirements/resolve")
def resolve_requirement_endpoint() -> Tuple[Response, int]:
    parsed, errors = validate_requirement_resolution_request(
        request.get_data(cache=True),
        is_json=request.is_json,
    )
    if errors:
        return error_response(errors[0]["message"], errors=errors)

    assert parsed is not None
    try:
        resolution = resolve_requirement_or_decision(
            parsed["projectDescription"],
            parsed["analysis"],
            target_id=parsed["targetId"],
            answer=parsed["answer"],
            edited_text=parsed["editedText"],
            category=parsed["category"],
        )
    except ResolutionInputError as error:
        return error_response(
            error.message,
            code=error.code,
            status_code=400,
        )

    return success_response(
        {"resolution": resolution},
        message="Requirement resolution evaluated.",
    )
