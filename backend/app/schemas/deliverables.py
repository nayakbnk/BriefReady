"""Typed and validated generated deliverables checklist response."""

import re
from typing import Any, List, Literal, TypedDict, cast


class DeliverableItem(TypedDict):
    id: str
    title: str
    description: str
    sourceRequirementId: str
    evidence: str
    status: Literal["pending"]
    source: Literal["generated"]


class DeliverablesSchemaError(ValueError):
    """Raised when generated deliverables do not match the response schema."""


def validate_deliverables(value: Any) -> List[DeliverableItem]:
    if not isinstance(value, list):
        raise DeliverablesSchemaError("deliverables must be an array.")

    validated: List[DeliverableItem] = []
    item_ids = set()
    requirement_ids = set()
    expected_fields = {
        "id",
        "title",
        "description",
        "sourceRequirementId",
        "evidence",
        "status",
        "source",
    }
    for index, item in enumerate(value):
        if not isinstance(item, dict) or set(item) != expected_fields:
            raise DeliverablesSchemaError(
                f"deliverables[{index}] has an invalid structure."
            )
        if not isinstance(item["id"], str) or not re.fullmatch(
            r"DEL-(?:UNC-)?\d{3,}", item["id"]
        ):
            raise DeliverablesSchemaError(f"deliverables[{index}].id is invalid.")
        if item["id"] in item_ids:
            raise DeliverablesSchemaError("deliverable IDs must be unique.")
        item_ids.add(item["id"])
        if not isinstance(item["sourceRequirementId"], str) or not re.fullmatch(
            r"(?:REQ|UNC)-\d{3,}", item["sourceRequirementId"]
        ):
            raise DeliverablesSchemaError(
                f"deliverables[{index}].sourceRequirementId is invalid."
            )
        if item["sourceRequirementId"] in requirement_ids:
            raise DeliverablesSchemaError(
                "Each confirmed requirement can create only one checklist item."
            )
        requirement_ids.add(item["sourceRequirementId"])
        if not isinstance(item["title"], str) or not item["title"].strip():
            raise DeliverablesSchemaError(
                f"deliverables[{index}].title must be non-empty."
            )
        if not isinstance(item["description"], str):
            raise DeliverablesSchemaError(
                f"deliverables[{index}].description must be a string."
            )
        if not isinstance(item["evidence"], str) or not item["evidence"].strip():
            raise DeliverablesSchemaError(
                f"deliverables[{index}].evidence must be non-empty."
            )
        if item["status"] != "pending" or item["source"] != "generated":
            raise DeliverablesSchemaError(
                f"deliverables[{index}] has an invalid generated status."
            )
        validated.append(dict(item))
    return cast(List[DeliverableItem], validated)
