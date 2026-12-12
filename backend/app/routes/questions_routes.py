from typing import Tuple

from flask import Blueprint, Response, request

from app.schemas.clarification_questions import ClarificationQuestionsSchemaError
from app.services.clarification_service import generate_clarification_questions
from app.services.requirement_resolution_service import ResolutionInputError
from app.services.verified_analysis import VerifiedAnalysisInputError
from app.utils.response import error_response, success_response
from app.validators.request_validator import (
    validate_analysis_artifact_request_with_resolutions,
)

questions_blueprint = Blueprint("questions", __name__)


@questions_blueprint.post("/questions")
def create_clarification_questions() -> Tuple[Response, int]:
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
        questions = generate_clarification_questions(
            project_description,
            analysis,
            resolutions,
        )
    except (
        VerifiedAnalysisInputError,
        ResolutionInputError,
        ClarificationQuestionsSchemaError,
    ):
        return error_response(
            "The supplied analysis is invalid or could not be verified.",
            code="INVALID_ANALYSIS",
            status_code=400,
        )

    return success_response(
        {"questions": questions},
        message="Clarification questions generated successfully.",
    )
