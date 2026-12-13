"""Orchestration for grounded project request analysis."""

import json
from json import JSONDecodeError
import logging
import re
from typing import Any, Mapping

from app.prompts.analysis_system_prompt import SYSTEM_PROMPT
from app.schemas.analysis_response import (
    AnalysisResponse,
    AnalysisSchemaError,
    normalize_llm_analysis_payload,
    validate_analysis_response,
)
from app.services.llm_errors import LLMServiceError
from app.services.llm_service import request_json_completion
from app.validators.evidence_verifier import verify_analysis_response

logger = logging.getLogger(__name__)

_FENCED_JSON_PATTERN = re.compile(
    r"```(?:json)?\s*\r?\n(.*?)\r?\n\s*```",
    re.DOTALL | re.IGNORECASE,
)


def _strip_json_code_fence(text: str) -> str:
    stripped = text.strip()
    if stripped.startswith("```"):
        lines = stripped.splitlines()
        if len(lines) >= 2 and lines[0].startswith("```") and lines[-1].strip() == "```":
            return "\n".join(lines[1:-1]).strip()
    fence_match = _FENCED_JSON_PATTERN.search(stripped)
    if fence_match:
        return fence_match.group(1).strip()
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
        logger.warning("Analysis failed: category=LLM_EMPTY_RESPONSE")
        raise LLMServiceError(
            "The LLM provider returned an empty response.",
            "LLM_EMPTY_RESPONSE",
            502,
        )

    cleaned_response = _strip_json_code_fence(response_text)
    try:
        parsed_response = json.loads(cleaned_response)
    except (JSONDecodeError, TypeError) as error:
        logger.warning(
            "Analysis failed: category=LLM_INVALID_JSON error=%s length=%s",
            type(error).__name__,
            len(cleaned_response),
        )
        raise LLMServiceError(
            "The LLM provider returned malformed JSON. Please try again.",
            "LLM_INVALID_JSON",
            502,
        ) from error

    normalized_response = normalize_llm_analysis_payload(parsed_response)
    try:
        validated_response = validate_analysis_response(normalized_response)
    except AnalysisSchemaError as error:
        logger.warning(
            "Analysis failed: category=LLM_INVALID_RESPONSE schema_error=%s",
            error,
        )
        raise LLMServiceError(
            "The LLM provider returned a response that did not match the required analysis format.",
            "LLM_INVALID_RESPONSE",
            502,
        ) from error

    try:
        return verify_analysis_response(project_description, validated_response)
    except (AnalysisSchemaError, IndexError, KeyError, TypeError, ValueError) as error:
        logger.warning(
            "Analysis failed: category=ANALYSIS_VERIFICATION_FAILED error=%s",
            type(error).__name__,
        )
        raise LLMServiceError(
            "The analysis response could not be safely verified against the original request.",
            "ANALYSIS_VERIFICATION_FAILED",
            502,
        ) from error
