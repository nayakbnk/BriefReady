from typing import Tuple

from flask import Blueprint, Response, request

from app.schemas.project_brief import BriefSchemaError
from app.services.brief_service import generate_project_brief
from app.utils.response import error_response, success_response
from app.validators.request_validator import (
    validate_analysis_artifact_request_with_resolutions,
)

brief_blueprint = Blueprint("brief", __name__)


@brief_blueprint.post("/brief")
def create_project_brief() -> Tuple[Response, int]:
    project_description, analysis, resolutions, errors = (
        validate_analysis_artifact_request_with_resolutions(
            request.get_data(cache=True),
            is_json=request.is_json,
        )
    )
    if errors:
        return error_response(errors[0]["message"], errors=errors)

    assert project_description is not None
    assert analysis is not None
    try:
        project_brief = generate_project_brief(
            project_description,
            analysis,
            resolutions,
        )
    except BriefSchemaError:
        return error_response(
            "The supplied analysis is invalid or could not be verified.",
            code="INVALID_ANALYSIS",
            status_code=400,
        )

    return success_response(
        {"projectBrief": project_brief},
        message="Project brief generated successfully.",
    )
