from io import BytesIO
from typing import Callable, Tuple, Union

from flask import Blueprint, Response, current_app, request, send_file

from app.schemas.document_export import DocumentExportRequest
from app.schemas.project_brief import BriefSchemaError
from app.services.document_export_service import (
    DocumentExportDataError,
    ProjectDocumentContent,
    generate_docx_document,
    generate_pdf_document,
    prepare_project_document,
)
from app.services.verified_analysis import VerifiedAnalysisInputError
from app.utils.response import error_response
from app.validators.request_validator import validate_document_export_request

export_blueprint = Blueprint("document_exports", __name__)


def _export_response(
    generator: Callable[[ProjectDocumentContent], Tuple[bytes, str]],
    mimetype: str,
    error_label: str,
) -> Union[Response, Tuple[Response, int]]:
    export_request, errors = validate_document_export_request(
        request.get_data(cache=True),
        is_json=request.is_json,
    )
    if errors:
        return error_response(errors[0]["message"], errors=errors)

    assert export_request is not None
    try:
        content = prepare_project_document(export_request)
        document, filename = generator(content)
    except (DocumentExportDataError, BriefSchemaError, VerifiedAnalysisInputError):
        return error_response(
            "The supplied project information could not be verified for export.",
            code="INVALID_EXPORT_DATA",
            status_code=400,
        )
    except Exception:
        current_app.logger.exception("%s document generation failed.", error_label)
        return error_response(
            f"BriefReady could not generate the {error_label} document.",
            code="DOCUMENT_GENERATION_FAILED",
            status_code=500,
        )

    response = send_file(
        BytesIO(document),
        mimetype=mimetype,
        as_attachment=True,
        download_name=filename,
        max_age=0,
    )
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@export_blueprint.post("/exports/pdf")
def export_project_pdf() -> Union[Response, Tuple[Response, int]]:
    return _export_response(
        generate_pdf_document,
        "application/pdf",
        "PDF",
    )


@export_blueprint.post("/exports/docx")
def export_project_docx() -> Union[Response, Tuple[Response, int]]:
    return _export_response(
        generate_docx_document,
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "Word",
    )
