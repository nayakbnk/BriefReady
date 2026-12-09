from typing import Dict, List, Optional, Tuple

from flask import Response, jsonify


def success_response(
    data: object,
    message: str = "Request received successfully.",
    status_code: int = 200,
) -> Tuple[Response, int]:
    return (
        jsonify(
            {
                "success": True,
                "message": message,
                "data": data,
            }
        ),
        status_code,
    )


def error_response(
    message: str,
    code: str = "BAD_REQUEST",
    status_code: int = 400,
    errors: Optional[List[Dict[str, str]]] = None,
) -> Tuple[Response, int]:
    error_details = errors or [{"code": code, "message": message}]
    return (
        jsonify(
            {
                "success": False,
                "message": message,
                "errors": error_details,
            }
        ),
        status_code,
    )
