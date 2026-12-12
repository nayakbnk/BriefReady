from typing import Tuple

from flask import Blueprint, Response, request

from app.schemas.deliverables import DeliverablesSchemaError
from app.services.deliverables_service import generate_deliverables
from app.services.requirement_resolution_service import ResolutionInputError
from app.services.verified_analysis import VerifiedAnalysisInputError
from app.utils.response import error_response, success_response
from app.validators.request_validator import (
    validate_analysis_artifact_request_with_resolutions,
)

deliverables_blueprint = Blueprint("deliverables", __name__)


@deliverables_blueprint.post("/deliverables")
def create_deliverables() -> Tuple[Response, int]:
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
        deliverables = generate_deliverables(
            project_description,
            analysis,
            resolutions,
        )
    except (
        VerifiedAnalysisInputError,
        ResolutionInputError,
        DeliverablesSchemaError,
    ):
        return error_response(
            "The supplied analysis is invalid or could not be verified.",
            code="INVALID_ANALYSIS",
            status_code=400,
        )

    return success_response(
        {"deliverables": deliverables},
        message="Deliverables checklist generated successfully.",
    )
