"""Orchestration for grounded project request analysis."""

import json
from json import JSONDecodeError
from typing import Any, Mapping

from app.prompts.analysis_system_prompt import SYSTEM_PROMPT
from app.schemas.analysis_response import (
    AnalysisResponse,
    AnalysisSchemaError,
    validate_analysis_response,
)
from app.services.llm_errors import LLMServiceError
from app.services.llm_service import request_json_completion
from app.validators.evidence_verifier import verify_analysis_response


def _strip_json_code_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip()
    return stripped


def analyze_project_description(
    project_description: str,
    config: Mapping[str, Any],
) -> AnalysisResponse:
    user_prompt = json.dumps(
        {"projectDescription": project_description},
        ensure_ascii=False,
    )
    response_text = request_json_completion(config, SYSTEM_PROMPT, user_prompt)
    if not isinstance(response_text, str) or not response_text.strip():
        raise LLMServiceError(
            "The LLM provider returned an empty response.",
            "LLM_EMPTY_RESPONSE",
            502,
        )

    cleaned_response = _strip_json_code_fence(response_text)
    try:
        parsed_response = json.loads(cleaned_response)
    except (JSONDecodeError, TypeError) as error:
        raise LLMServiceError(
            "The LLM provider returned malformed JSON. Please try again.",
            "LLM_INVALID_JSON",
            502,
        ) from error

    try:
        validated_response = validate_analysis_response(parsed_response)
    except AnalysisSchemaError as error:
        raise LLMServiceError(
            "The LLM provider returned a response that did not match the required analysis format.",
            "LLM_INVALID_RESPONSE",
            502,
        ) from error

    try:
        return verify_analysis_response(project_description, validated_response)
    except (AnalysisSchemaError, IndexError, KeyError, TypeError, ValueError) as error:
        raise LLMServiceError(
            "The analysis response could not be safely verified against the original request.",
            "ANALYSIS_VERIFICATION_FAILED",
            502,
        ) from error
