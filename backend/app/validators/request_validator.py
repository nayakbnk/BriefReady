import json
from json import JSONDecodeError
from typing import Any, Dict, List, Optional, Tuple

from app.schemas.document_export import (
    DocumentExportRequest,
    DocumentExportSchemaError,
    validate_document_export_payload,
)

MIN_PROJECT_DESCRIPTION_LENGTH = 20
MAX_PROJECT_DESCRIPTION_LENGTH = 10000


def _validation_error(code: str, message: str) -> Tuple[None, List[Dict[str, str]]]:
    return None, [{"code": code, "message": message}]


def _parse_json_object(
    raw_body: bytes,
    *,
    is_json: bool,
) -> Tuple[Optional[Dict[str, Any]], List[Dict[str, str]]]:
    if not raw_body.strip():
        _, errors = _validation_error(
            "MISSING_BODY",
            "A JSON request body is required.",
        )
        return None, errors

    if not is_json:
        _, errors = _validation_error(
            "INVALID_JSON",
            "Request body must be valid JSON.",
        )
        return None, errors

    try:
        payload = json.loads(raw_body)
    except (JSONDecodeError, UnicodeDecodeError):
        _, errors = _validation_error(
            "INVALID_JSON",
            "Request body must be valid JSON.",
        )
        return None, errors

    if not isinstance(payload, dict):
        _, errors = _validation_error(
            "INVALID_BODY",
            "Request body must be a JSON object.",
        )
        return None, errors
    return payload, []


def _validate_project_description(
    payload: Dict[str, Any],
) -> Tuple[Optional[str], List[Dict[str, str]]]:
    if "projectDescription" not in payload:
        return _validation_error(
            "MISSING_PROJECT_DESCRIPTION",
            "projectDescription is required.",
        )

    project_description = payload["projectDescription"]
    if not isinstance(project_description, str):
        return _validation_error(
            "INVALID_PROJECT_DESCRIPTION",
            "projectDescription must be a string.",
        )

    if len(project_description) > MAX_PROJECT_DESCRIPTION_LENGTH:
        return _validation_error(
            "PROJECT_DESCRIPTION_TOO_LONG",
            "projectDescription must not exceed 10,000 characters.",
        )

    trimmed_description = project_description.strip()
    if not trimmed_description:
        return _validation_error(
            "EMPTY_PROJECT_DESCRIPTION",
            "projectDescription must not be empty.",
        )

    if len(trimmed_description) < MIN_PROJECT_DESCRIPTION_LENGTH:
        return _validation_error(
            "PROJECT_DESCRIPTION_TOO_SHORT",
            "projectDescription must contain at least 20 characters.",
        )

    return project_description, []


def validate_project_request(
    raw_body: bytes,
    *,
    is_json: bool,
) -> Tuple[Optional[str], List[Dict[str, str]]]:
    payload, errors = _parse_json_object(raw_body, is_json=is_json)
    if errors:
        return None, errors

    assert payload is not None
    return _validate_project_description(payload)


def validate_analysis_artifact_request(
    raw_body: bytes,
    *,
    is_json: bool,
) -> Tuple[Optional[str], Optional[Dict[str, Any]], List[Dict[str, str]]]:
    payload, errors = _parse_json_object(raw_body, is_json=is_json)
    if errors:
        return None, None, errors

    assert payload is not None
    project_description, errors = _validate_project_description(payload)
    if errors:
        return None, None, errors

    if "analysis" not in payload:
        _, errors = _validation_error("MISSING_ANALYSIS", "analysis is required.")
        return None, None, errors
    if not isinstance(payload["analysis"], dict):
        _, errors = _validation_error("INVALID_ANALYSIS", "analysis must be an object.")
        return None, None, errors

    return project_description, payload["analysis"], []


def validate_project_brief_request(
    raw_body: bytes,
    *,
    is_json: bool,
) -> Tuple[Optional[str], Optional[Dict[str, Any]], List[Dict[str, str]]]:
    return validate_analysis_artifact_request(raw_body, is_json=is_json)


def validate_document_export_request(
    raw_body: bytes,
    *,
    is_json: bool,
) -> Tuple[Optional[DocumentExportRequest], List[Dict[str, str]]]:
    payload, errors = _parse_json_object(raw_body, is_json=is_json)
    if errors:
        return None, errors

    assert payload is not None
    description, errors = _validate_project_description(payload)
    if errors:
        return None, errors

    try:
        validated = validate_document_export_payload(payload)
    except DocumentExportSchemaError:
        _, errors = _validation_error(
            "INVALID_EXPORT_REQUEST",
            "Project document data is malformed or contains unsupported fields.",
        )
        return None, errors

    assert description is not None
    validated["projectDescription"] = description
    return validated, []
