from io import BytesIO

import pytest
from docx import Document

from app import create_app
from app.services.document_export_service import safe_document_filename


@pytest.fixture
def client():
    return create_app({"TESTING": True}).test_client()


def export_payload():
    project_description = (
        "Build a website for our business and include contact details."
    )
    analysis = {
        "projectOverview": "Build a website for our business.",
        "confirmedRequirements": [
            {
                "id": "REQ-001",
                "requirement": "Build a website",
                "evidence": "Build a website",
                "category": "functional",
                "status": "confirmed",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "Build a website",
                    "status": "confirmed",
                    "reason": "The wording is supported by the request.",
                },
            }
        ],
        "unclearRequirements": [],
        "missingInformation": [
            {
                "id": "MIS-001",
                "field": "target audience",
                "reason": "The intended audience is not specified.",
                "status": "missing",
                "verification": {
                    "quoteFound": False,
                    "matchType": "none",
                    "interpretationSupported": False,
                    "matchedEvidence": None,
                    "status": "missing",
                    "reason": "The field is not present in the request.",
                },
            }
        ],
        "unverifiedRequirements": [],
        "contradictions": [],
        "constraints": [],
        "deadlines": [],
        "responsibilities": [],
        "potentialDeliverables": [],
        "clarificationQuestions": [],
    }

    def item(item_id, text, status="missing", evidence=None, note=None):
        return {
            "id": item_id,
            "sourceId": None,
            "text": text,
            "status": status,
            "evidence": evidence,
            "note": note,
        }

    brief = {
        "title": "To be confirmed",
        "overview": "Verified request scope: Build a website",
        "objectives": [item("brief-objective-tbc", "To be confirmed")],
        "confirmedRequirements": [
            item(
                "brief-REQ-001",
                "Build a website",
                "confirmed",
                "Build a website",
            )
        ],
        "functionalRequirements": [
            item(
                "brief-REQ-001",
                "Build a website",
                "confirmed",
                "Build a website",
            )
        ],
        "potentialDeliverables": [],
        "constraints": [],
        "deadlines": [],
        "milestones": [],
        "responsibilities": [],
        "acceptanceCriteria": [
            item("brief-acceptance-tbc", "To be confirmed")
        ],
        "unclearRequirements": [],
        "missingInformation": [
            item(
                "brief-MIS-001",
                "target audience",
                "missing",
                note="To be confirmed. The intended audience is not specified.",
            )
        ],
    }
    return {
        "projectDescription": project_description,
        "analysis": analysis,
        "brief": brief,
        "deliverables": [
            {
                "id": "DEL-001",
                "title": "Build a website",
                "description": "",
                "sourceRequirementId": "REQ-001",
                "evidence": "Build a website",
                "status": "completed",
                "source": "generated",
            }
        ],
        "questions": [
            {
                "id": "Q-001",
                "question": "Who is the intended target audience?",
                "priority": "high",
                "reason": (
                    "The original request does not provide a value for target audience."
                ),
                "relatedRequirementId": None,
                "relatedField": "target audience",
                "sourceType": "missing_information",
                "evidence": None,
                "resolved": True,
                "note": "The client will confirm this before kickoff.",
            }
        ],
    }


def test_pdf_export_returns_a_valid_download_and_safe_filename(client):
    response = client.post("/api/exports/pdf", json=export_payload())

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF-")
    assert response.headers["Content-Disposition"].endswith(
        'filename=briefready-to-be-confirmed.pdf'
    )
    assert response.headers["Cache-Control"] == "no-store"
    assert response.headers["X-Content-Type-Options"] == "nosniff"


def test_docx_export_returns_an_editable_word_document(client):
    response = client.post("/api/exports/docx", json=export_payload())

    assert response.status_code == 200
    assert response.mimetype == (
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    )
    document = Document(BytesIO(response.data))
    paragraphs = "\n".join(paragraph.text for paragraph in document.paragraphs)
    table_text = "\n".join(
        cell.text
        for table in document.tables
        for row in table.rows
        for cell in row.cells
    )
    assert "Build a website" in paragraphs
    assert "Completed" in table_text
    assert "Verified requirement" in table_text
    assert "Clarification questions" in paragraphs
    assert "Resolved" in paragraphs
    assert "The client will confirm before kickoff." in paragraphs
    assert "Page " in document.sections[0].footer.paragraphs[0].text
    assert response.headers["Content-Disposition"].endswith(
        'filename=briefready-to-be-confirmed.docx'
    )


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"projectDescription": "A valid project description."},
        {
            **export_payload(),
            "brief": {"title": "Invalid brief"},
        },
        {
            **export_payload(),
            "unexpectedHtml": "<b>not a supported field</b>",
        },
        {
            **export_payload(),
            "analysis": [],
        },
    ],
)
def test_export_endpoints_reject_missing_or_malformed_fields(client, payload):
    response = client.post("/api/exports/pdf", json=payload)

    assert response.status_code == 400
    assert response.is_json
    assert response.get_json()["success"] is False


def test_export_rejects_non_json_bodies(client):
    response = client.post(
        "/api/exports/docx",
        data="<script>not a JSON request</script>",
        content_type="text/plain",
    )

    assert response.status_code == 400
    assert response.get_json()["errors"][0]["code"] == "INVALID_JSON"


def test_pdf_export_handles_a_maximum_length_project_description(client):
    payload = export_payload()
    prefix = "Build a website for our business. "
    payload["projectDescription"] = prefix + "x" * (10_000 - len(prefix))

    response = client.post("/api/exports/pdf", json=payload)

    assert response.status_code == 200
    assert response.data.startswith(b"%PDF-")


def test_docx_export_preserves_special_characters_as_plain_text(client):
    payload = export_payload()
    payload["brief"]["overview"] = (
        'Café & Co. <script>alert("x")</script> — reviewed.'
    )

    response = client.post("/api/exports/docx", json=payload)

    assert response.status_code == 200
    document = Document(BytesIO(response.data))
    paragraphs = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert 'Café & Co. <script>alert("x")</script> — reviewed.' in paragraphs


def test_pdf_export_handles_special_characters_and_html_as_plain_text(client):
    payload = export_payload()
    payload["brief"]["overview"] = (
        'Café & Co. <script>alert("x")</script> — reviewed.'
    )

    response = client.post("/api/exports/pdf", json=payload)

    assert response.status_code == 200
    assert response.data.startswith(b"%PDF-")


def test_export_marks_user_edited_confirmed_requirement_as_unverified(client):
    payload = export_payload()
    payload["brief"]["confirmedRequirements"][0]["text"] = (
        "Build a website with online payment processing"
    )
    payload["brief"]["functionalRequirements"][0]["text"] = (
        "Build a website with online payment processing"
    )

    response = client.post("/api/exports/docx", json=payload)

    assert response.status_code == 200
    document = Document(BytesIO(response.data))
    paragraphs = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "Edited by user - not verified" in paragraphs
    assert "Build a website with online payment processing" in paragraphs
    assert "Evidence: Build a website" not in paragraphs


def test_safe_filename_removes_paths_and_unsupported_characters():
    filename = safe_document_filename("../../Résumé / Q4?", "pdf")

    assert filename == "briefready-resume-q4.pdf"
    assert "/" not in filename
    assert "\\" not in filename
