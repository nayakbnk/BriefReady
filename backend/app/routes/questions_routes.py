from typing import Tuple

from flask import Blueprint, Response, request

from app.services.clarification_service import generate_clarification_questions
from app.services.verified_analysis import VerifiedAnalysisInputError
from app.utils.response import error_response, success_response
from app.validators.request_validator import validate_analysis_artifact_request

questions_blueprint = Blueprint("questions", __name__)


@questions_blueprint.post("/questions")
def create_clarification_questions() -> Tuple[Response, int]:
    project_description, analysis, errors = validate_analysis_artifact_request(
        request.get_data(cache=True),
        is_json=request.is_json,
    )
    if errors:
        return error_response(errors[0]["message"], errors=errors)

    assert project_description is not None
    assert analysis is not None
    try:
        questions = generate_clarification_questions(project_description, analysis)
    except VerifiedAnalysisInputError:
        return error_response(
            "The supplied analysis is invalid or could not be verified.",
            code="INVALID_ANALYSIS",
            status_code=400,
        )

    return success_response(
        {"questions": questions},
        message="Clarification questions generated successfully.",
    )
