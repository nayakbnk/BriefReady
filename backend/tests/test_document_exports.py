from io import BytesIO

import pytest
from docx import Document

from app import create_app
from app.services import brief_service, clarification_service, deliverables_service
from app.services.document_export_service import (
    prepare_project_document,
    safe_document_filename,
)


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
    assert "The client will confirm this before kickoff." in paragraphs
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


def _reconciliation_export_payload():
    project_description = (
        "Build a website for customer orders. "
        "Include a searchable catalog for products. "
        "The design should look modern. "
        "Reports should load fast."
    )
    analysis = {
        "projectOverview": "Customer ordering website.",
        "confirmedRequirements": [
            {
                "id": "REQ-001",
                "requirement": "Build a website for customer orders.",
                "evidence": "Build a website for customer orders.",
                "category": "functional",
                "status": "confirmed",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "Build a website for customer orders.",
                    "status": "confirmed",
                    "reason": "The wording is supported by the request.",
                },
            },
            {
                "id": "REQ-002",
                "requirement": "Include a searchable catalog for products.",
                "evidence": "Include a searchable catalog for products.",
                "category": "functional",
                "status": "confirmed",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": True,
                    "matchedEvidence": "Include a searchable catalog for products.",
                    "status": "confirmed",
                    "reason": "The wording is supported by the request.",
                },
            },
        ],
        "unclearRequirements": [
            {
                "id": "UNC-001",
                "requirement": "The design should look modern.",
                "evidence": "The design should look modern.",
                "reason": "Modern is subjective.",
                "status": "unclear",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": False,
                    "matchedEvidence": "The design should look modern.",
                    "status": "unclear",
                    "reason": "Requires specific visual criteria.",
                },
            },
            {
                "id": "UNC-002",
                "requirement": "Reports should load fast.",
                "evidence": "Reports should load fast.",
                "reason": "Fast is subjective.",
                "status": "unclear",
                "verification": {
                    "quoteFound": True,
                    "matchType": "exact",
                    "interpretationSupported": False,
                    "matchedEvidence": "Reports should load fast.",
                    "status": "unclear",
                    "reason": "Requires measurable latency target.",
                },
            },
        ],
        "missingInformation": [
            {
                "id": "MIS-001",
                "field": "budget",
                "reason": "Project budget is not stated.",
                "status": "missing",
                "verification": {
                    "quoteFound": False,
                    "matchType": "none",
                    "interpretationSupported": False,
                    "matchedEvidence": None,
                    "status": "missing",
                    "reason": "Budget is absent from the request.",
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
    resolutions = {
        "requirements": {
            "REQ-002": {
                "text": "Include an accessible searchable product catalog.",
                "category": "design",
            },
            "UNC-001": {
                "text": "Follow WCAG 2.1 AA contrast with #202020 and #FAF8F2 palette.",
                "category": "design",
                "clarificationAnswer": "Use WCAG 2.1 AA contrast with #202020 and #FAF8F2 palette.",
                "promote": True,
            },
        },
        "decisions": {
            "MIS-001": {
                "answer": "$12,000 fixed project budget",
            }
        },
    }
    brief = brief_service.generate_project_brief(
        project_description,
        analysis,
        resolutions,
    )
    deliverables = deliverables_service.generate_deliverables(
        project_description,
        analysis,
        resolutions,
    )
    questions = [
        {
            **q,
            "resolved": False,
            "note": "",
        }
        for q in clarification_service.generate_clarification_questions(
            project_description,
            analysis,
            resolutions,
        )
    ]
    return {
        "projectDescription": project_description,
        "analysis": analysis,
        "brief": brief,
        "deliverables": deliverables,
        "questions": questions,
        "resolutions": resolutions,
    }


def test_docx_export_reconciles_source_verified_edited_clarified_and_unresolved():
    app = create_app({"TESTING": True})
    client = app.test_client()
    payload = _reconciliation_export_payload()

    response = client.post("/api/exports/docx", json=payload)

    assert response.status_code == 200
    document = Document(BytesIO(response.data))
    paragraphs = "\n".join(paragraph.text for paragraph in document.paragraphs)
    table_text = "\n".join(
        cell.text
        for table in document.tables
        for row in table.rows
        for cell in row.cells
    )

    # 1. Source-verified untouched requirement
    assert "[Confirmed (source-verified)] Build a website for customer orders." in paragraphs
    assert "Evidence: Build a website for customer orders." in paragraphs

    # 2. User-edited requirement preserves original wording and source quote
    assert (
        "[Edited by user (base requirement source-verified)] "
        "Include an accessible searchable product catalog."
    ) in paragraphs
    assert "Original client requirement: Include a searchable catalog for products." in paragraphs
    assert "Category updated by user: functional -> design" in paragraphs
    assert "Original source quote: Include a searchable catalog for products." in paragraphs

    # 3. Clarified requirement keeps user answer distinct from original client statement
    assert (
        "[Clarified by user (not an original client statement)] "
        "Follow WCAG 2.1 AA contrast with #202020 and #FAF8F2 palette."
    ) in paragraphs
    assert "Original client requirement (unclear): The design should look modern." in paragraphs
    assert (
        "User clarification answer (not an original client statement): "
        "Use WCAG 2.1 AA contrast with #202020 and #FAF8F2 palette."
    ) in paragraphs
    assert "Original source quote: The design should look modern." in paragraphs

    # 4. Unresolved requirement stays unclear and is never marked confirmed
    assert "[Unclear - unresolved] Reports should load fast." in paragraphs
    assert "[Confirmed (source-verified)] Reports should load fast." not in paragraphs

    # 5. Resolved missing decision is distinct from client-provided statements
    assert "[Resolved by user decision (not an original client statement)] budget" in paragraphs
    assert "User decision (not in original client request): $12,000 fixed project budget" in paragraphs

    # 6. Deliverables table distinguishes verified, edited, and clarified deliverables
    assert "Verified requirement" in table_text
    assert "Edited by user (base requirement source-verified)" in table_text
    assert "Clarified by user (not an original client statement)" in table_text
    assert "Requirement: UNC-001" in table_text
    assert "Original source quote: The design should look modern." in table_text


def test_pdf_export_reconciles_resolutions_and_returns_valid_pdf(client, monkeypatch):
    from app.routes import document_exports as exports_route

    captured_content = []
    real_generate_pdf = exports_route.generate_pdf_document

    def spy_generate_pdf(content):
        captured_content.append(content)
        return real_generate_pdf(content)

    monkeypatch.setattr(exports_route, "generate_pdf_document", spy_generate_pdf)

    payload = _reconciliation_export_payload()
    response = client.post("/api/exports/pdf", json=payload)

    assert response.status_code == 200
    assert response.mimetype == "application/pdf"
    assert response.data.startswith(b"%PDF-")
    assert len(captured_content) == 1

    content = captured_content[0]
    sections = dict(content.brief_sections)
    confirmed = sections["Confirmed requirements"]
    unclear = sections["Unclear requirements"]
    missing = sections["Missing information"]

    by_text = {item.text: item for item in confirmed}
    assert by_text["Build a website for customer orders."].classification == "Confirmed (source-verified)"
    assert by_text["Build a website for customer orders."].evidence_label == "Evidence"

    edited = by_text["Include an accessible searchable product catalog."]
    assert edited.classification == "Edited by user (base requirement source-verified)"
    assert edited.evidence_label == "Original source quote"
    assert edited.evidence == ("Include a searchable catalog for products.",)
    assert "Original client requirement: Include a searchable catalog for products." in (edited.note or "")

    clarified = by_text["Follow WCAG 2.1 AA contrast with #202020 and #FAF8F2 palette."]
    assert clarified.classification == "Clarified by user (not an original client statement)"
    assert clarified.evidence_label == "Original source quote"
    assert clarified.evidence == ("The design should look modern.",)
    assert "User clarification answer (not an original client statement):" in (clarified.note or "")

    assert unclear[0].text == "Reports should load fast."
    assert unclear[0].classification == "Unclear - unresolved"
    assert missing[0].classification == "Resolved by user decision (not an original client statement)"


def test_export_never_marks_unresolved_or_vaguely_clarified_requirement_as_confirmed(client):
    payload = _reconciliation_export_payload()
    payload["resolutions"]["requirements"]["UNC-002"] = {
        "clarificationAnswer": "Make it quick",
        "promote": True,
    }
    # Rebuild brief/deliverables with the attempted vague promotion: UNC-002 remains unclear
    payload["brief"] = brief_service.generate_project_brief(
        payload["projectDescription"],
        payload["analysis"],
        payload["resolutions"],
    )
    # Even if a client injects UNC-002 into brief.confirmedRequirements as confirmed,
    # export reconciliation must refuse to confirm or verify it.
    payload["brief"]["confirmedRequirements"].append(
        {
            "id": "brief-UNC-002",
            "sourceId": "UNC-002",
            "text": "Reports should load fast.",
            "status": "confirmed",
            "evidence": "Reports should load fast.",
            "note": None,
        }
    )

    content = prepare_project_document(payload)
    sections = dict(content.brief_sections)
    injected = [
        item for item in sections["Confirmed requirements"]
        if item.text == "Reports should load fast."
    ][0]
    assert injected.classification == "Unresolved - not verified"
    assert injected.evidence == ()
    assert sections["Unclear requirements"][0].classification == "Unclear - unresolved (edited by user)"
    assert "not original client statement" not in injected.classification.lower()

    docx_response = client.post("/api/exports/docx", json=payload)
    pdf_response = client.post("/api/exports/pdf", json=payload)
    assert docx_response.status_code == 200
    assert pdf_response.status_code == 200

    document = Document(BytesIO(docx_response.data))
    paragraphs = "\n".join(paragraph.text for paragraph in document.paragraphs)
    assert "[Unresolved - not verified] Reports should load fast." in paragraphs
    assert "[Confirmed (source-verified)] Reports should load fast." not in paragraphs


@pytest.mark.parametrize(
    "bad_resolutions",
    [
        [],
        "invalid",
        {"requirements": {"BAD-1": {"text": "Nope"}}, "decisions": {}},
    ],
)
def test_export_rejects_malformed_resolutions_while_preserving_null_compatibility(
    client, bad_resolutions
):
    payload = export_payload()
    payload["resolutions"] = None
    ok_response = client.post("/api/exports/pdf", json=payload)
    assert ok_response.status_code == 200

    bad_payload = export_payload()
    bad_payload["resolutions"] = bad_resolutions
    bad_response = client.post("/api/exports/docx", json=bad_payload)
    assert bad_response.status_code == 400
    assert bad_response.get_json()["success"] is False
