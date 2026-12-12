"""Build source-grounded PDF and DOCX exports without writing temporary files."""

import re
import unicodedata
from dataclasses import dataclass
from io import BytesIO
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

from app.schemas.document_export import (
    DocumentExportRequest,
    ExportBriefItem,
    ExportDeliverable,
    ExportQuestion,
)
from app.schemas.project_brief import BriefSchemaError, ProjectBrief
from app.services.brief_service import generate_project_brief
from app.services.clarification_service import generate_clarification_questions
from app.services.deliverables_service import generate_deliverables
from app.services.requirement_resolution_service import (
    ResolutionInputError,
    build_synchronized_baseline,
)
from app.services.verified_analysis import VerifiedAnalysisInputError, reverify_analysis

_TO_BE_CONFIRMED = "To be confirmed"
_BRIEF_SECTIONS: Tuple[Tuple[str, str], ...] = (
    ("objectives", "Project objectives"),
    ("confirmedRequirements", "Confirmed requirements"),
    ("functionalRequirements", "Functional requirements"),
    ("unclearRequirements", "Unclear requirements"),
    ("missingInformation", "Missing information"),
    ("potentialDeliverables", "Potential deliverables"),
    ("constraints", "Constraints"),
    ("deadlines", "Deadlines"),
    ("milestones", "Milestones"),
    ("responsibilities", "Responsibilities"),
    ("acceptanceCriteria", "Acceptance criteria"),
)


@dataclass(frozen=True)
class DocumentItem:
    text: str
    classification: str
    evidence: Tuple[str, ...] = ()
    note: Optional[str] = None
    evidence_label: str = "Evidence"


@dataclass(frozen=True)
class DocumentDeliverable:
    title: str
    description: str
    status: str
    classification: str
    source_requirement: Optional[str]
    evidence: Optional[str]
    evidence_label: str = "Evidence"


@dataclass(frozen=True)
class DocumentQuestion:
    question: str
    priority: str
    reason: str
    status: str
    note: str
    related_requirement: Optional[str]
    related_field: Optional[str]
    classification: str
    evidence: Tuple[str, ...]


@dataclass(frozen=True)
class ProjectDocumentContent:
    project_description: str
    title: str
    title_note: Optional[str]
    overview: str
    overview_note: Optional[str]
    brief_sections: Tuple[Tuple[str, Tuple[DocumentItem, ...]], ...]
    contradictions: Tuple[DocumentItem, ...]
    deliverables: Optional[Tuple[DocumentDeliverable, ...]]
    questions: Optional[Tuple[DocumentQuestion, ...]]


class DocumentExportDataError(ValueError):
    """Raised when supplied document content cannot be safely reconciled."""


def _display_text(value: str) -> str:
    return value if value.strip() else _TO_BE_CONFIRMED


def _format_user_edited_note(
    original: Optional[Mapping[str, Any]],
    synced: Mapping[str, Any],
) -> str:
    lines: List[str] = []
    if original is not None:
        lines.append(f"Original client requirement: {original['requirement']}")
        if original.get("category") != synced.get("category"):
            lines.append(
                f"Category updated by user: {original.get('category')} -> {synced.get('category')}"
            )
    lines.append(
        "Subsequent user edit is not directly verified against the original client request; "
        "original source quote is preserved."
    )
    return "\n".join(lines)


def _format_clarified_note(
    original: Optional[Mapping[str, Any]],
    synced: Mapping[str, Any],
) -> str:
    lines: List[str] = []
    if original is not None:
        lines.append(f"Original client requirement (unclear): {original['requirement']}")
    if synced.get("clarificationAnswer"):
        lines.append(
            "User clarification answer (not an original client statement): "
            f"{synced['clarificationAnswer']}"
        )
    if synced.get("category"):
        lines.append(f"Category assigned by user: {synced['category']}")
    return "\n".join(lines)


def _format_unresolved_note(
    original: Optional[Mapping[str, Any]],
    synced: Optional[Mapping[str, Any]],
    default_note: Optional[str],
) -> Optional[str]:
    if synced is None or not synced.get("userModified"):
        return default_note
    lines: List[str] = []
    if original is not None and original.get("requirement") != synced.get("requirement"):
        lines.append(f"Original client requirement (unclear): {original['requirement']}")
    if synced.get("clarificationAnswer"):
        lines.append(
            "User clarification note (insufficient; remains unresolved): "
            f"{synced['clarificationAnswer']}"
        )
    if synced.get("reason"):
        lines.append(str(synced["reason"]))
    return "\n".join(lines) or default_note


def _brief_items(
    requested_items: Sequence[ExportBriefItem],
    verified_items: Sequence[dict[str, Any]],
    *,
    original_confirmed_by_id: Mapping[str, Mapping[str, Any]],
    original_unclear_by_id: Mapping[str, Mapping[str, Any]],
    synced_confirmed_by_id: Mapping[str, Mapping[str, Any]],
    synced_unclear_by_id: Mapping[str, Mapping[str, Any]],
    synced_missing_by_id: Mapping[str, Mapping[str, Any]],
) -> Tuple[DocumentItem, ...]:
    trusted_by_id = {item["id"]: item for item in verified_items}
    exported: List[DocumentItem] = []
    for item in requested_items:
        trusted = trusted_by_id.get(item["id"])
        source_id = trusted["sourceId"] if trusted is not None else item.get("sourceId")
        if trusted is not None and item["text"] == trusted["text"]:
            status = trusted["status"]
            evidence_label = "Evidence"
            evidence = trusted["evidence"]
            note = trusted["note"]
            synced_confirmed = (
                synced_confirmed_by_id.get(source_id) if source_id else None
            )
            synced_unclear = synced_unclear_by_id.get(source_id) if source_id else None
            synced_missing = synced_missing_by_id.get(source_id) if source_id else None

            if status == "confirmed" and synced_confirmed is not None:
                if synced_confirmed.get("clarifiedByUser"):
                    classification = "Clarified by user (not an original client statement)"
                    evidence_label = "Original source quote"
                    note = _format_clarified_note(
                        original_unclear_by_id.get(source_id or ""),
                        synced_confirmed,
                    )
                elif synced_confirmed.get("userModified"):
                    classification = "Edited by user (base requirement source-verified)"
                    evidence_label = "Original source quote"
                    note = _format_user_edited_note(
                        original_confirmed_by_id.get(source_id or ""),
                        synced_confirmed,
                    )
                else:
                    classification = "Confirmed (source-verified)"
            elif status == "unclear":
                if synced_unclear is not None and synced_unclear.get("userModified"):
                    classification = "Unclear - unresolved (edited by user)"
                    evidence_label = "Original source quote"
                    note = _format_unresolved_note(
                        original_unclear_by_id.get(source_id or ""),
                        synced_unclear,
                        trusted["note"],
                    )
                else:
                    classification = "Unclear - unresolved"
            elif status == "missing":
                if (
                    synced_missing is not None
                    and synced_missing.get("resolvedByUser")
                    and synced_missing.get("decisionAnswer")
                ):
                    classification = (
                        "Resolved by user decision (not an original client statement)"
                    )
                    note = (
                        "User decision (not in original client request): "
                        f"{synced_missing['decisionAnswer']}\n"
                        f"Missing detail context: {synced_missing['reason']}"
                    )
                else:
                    classification = "To be confirmed"
            elif status == "potential":
                classification = "Potential - not confirmed"
            else:
                classification = status.capitalize()
        else:
            if source_id and source_id in synced_unclear_by_id:
                classification = (
                    "Unclear - unresolved (edited by user - not verified)"
                    if trusted is not None
                    else "Unresolved - not verified"
                )
                note = (
                    "This requirement remains unresolved and is not confirmed "
                    "against the original client request."
                )
            elif trusted is not None:
                classification = "Edited by user - not verified"
                note = "This wording has not been re-verified against the original request."
            else:
                classification = "User-added - not verified"
                note = "This wording has not been re-verified against the original request."
            evidence = None
            evidence_label = "Evidence"
        exported.append(
            DocumentItem(
                text=_display_text(item["text"]),
                classification=classification,
                evidence=(evidence,) if evidence else (),
                note=note,
                evidence_label=evidence_label,
            )
        )
    return tuple(exported)


def _build_deliverables(
    requested: Optional[Sequence[ExportDeliverable]],
    verified_items: Sequence[dict[str, Any]],
    *,
    synced_confirmed_by_id: Mapping[str, Mapping[str, Any]],
) -> Optional[Tuple[DocumentDeliverable, ...]]:
    if requested is None:
        return None

    trusted_by_id = {item["id"]: item for item in verified_items}
    exported: List[DocumentDeliverable] = []
    for item in requested:
        trusted = trusted_by_id.get(item["id"])
        matches_verified = (
            item["source"] == "generated"
            and trusted is not None
            and item["title"] == trusted["title"]
            and item["description"] == trusted["description"]
            and item["sourceRequirementId"] == trusted["sourceRequirementId"]
            and item["evidence"] == trusted["evidence"]
        )
        if matches_verified and trusted is not None:
            source_req_id = trusted["sourceRequirementId"]
            synced_req = synced_confirmed_by_id.get(source_req_id) if source_req_id else None
            evidence_label = "Evidence"
            classification = "Verified requirement"
            if synced_req is not None and synced_req.get("clarifiedByUser"):
                classification = "Clarified by user (not an original client statement)"
                evidence_label = "Original source quote"
            elif synced_req is not None and synced_req.get("userModified"):
                classification = "Edited by user (base requirement source-verified)"
                evidence_label = "Original source quote"
            exported.append(
                DocumentDeliverable(
                    title=trusted["title"],
                    description=trusted["description"],
                    status=item["status"].capitalize(),
                    classification=classification,
                    source_requirement=source_req_id,
                    evidence=trusted["evidence"],
                    evidence_label=evidence_label,
                )
            )
        else:
            exported.append(
                DocumentDeliverable(
                    title=_display_text(item["title"]),
                    description=item["description"],
                    status=item["status"].capitalize(),
                    classification=(
                        "User-added - unconfirmed"
                        if item["source"] == "user"
                        else "Edited or unverified"
                    ),
                    source_requirement=None,
                    evidence=None,
                )
            )
    return tuple(exported)


def _build_questions(
    requested: Optional[Sequence[ExportQuestion]],
    verified_questions: Sequence[dict[str, Any]],
    *,
    synced_confirmed_by_id: Mapping[str, Mapping[str, Any]],
    synced_missing_by_id: Mapping[str, Mapping[str, Any]],
) -> Optional[Tuple[DocumentQuestion, ...]]:
    if requested is None:
        return None

    requested_by_id = {item["id"]: item for item in requested}
    known_ids = {item["id"] for item in verified_questions}
    unknown_questions = [item for item in requested if item["id"] not in known_ids]
    resolved_missing_by_field = {
        entry["field"].strip().casefold(): entry
        for entry in synced_missing_by_id.values()
        if entry.get("resolvedByUser")
    }
    exported: List[DocumentQuestion] = []

    for item in verified_questions:
        state = requested_by_id.get(item["id"])
        exported.append(
            DocumentQuestion(
                question=item["question"],
                priority=item["priority"],
                reason=item["reason"],
                status=(
                    "Resolved"
                    if state is not None and state["resolved"]
                    else "Unresolved"
                ),
                note=state["note"] if state is not None else "",
                related_requirement=item["relatedRequirementId"],
                related_field=item["relatedField"],
                classification="Verified clarification question",
                evidence=tuple(item["evidence"] or []),
            )
        )

    for item in unknown_questions:
        rel_req_id = item["relatedRequirementId"]
        rel_field = (item["relatedField"] or "").strip().casefold()
        synced_req = synced_confirmed_by_id.get(rel_req_id) if rel_req_id else None
        resolved_missing = (
            resolved_missing_by_field.get(rel_field)
            if rel_field and item["sourceType"] == "missing_information"
            else None
        )
        if synced_req is not None and synced_req.get("clarifiedByUser"):
            classification = "Clarified by user (not an original client statement)"
            status = (
                "Resolved"
                if item["resolved"] or synced_req.get("clarificationAnswer")
                else "Unresolved"
            )
            note = item["note"] or (synced_req.get("clarificationAnswer") or "")
            quote = synced_req["verification"].get("matchedEvidence")
            evidence = (quote,) if quote else ()
        elif resolved_missing is not None:
            classification = "Resolved by user decision (not an original client statement)"
            status = "Resolved"
            note = item["note"] or (resolved_missing.get("decisionAnswer") or "")
            evidence = ()
        else:
            classification = "User-added or unverified"
            status = "Resolved" if item["resolved"] else "Unresolved"
            note = item["note"]
            evidence = ()

        exported.append(
            DocumentQuestion(
                question=item["question"],
                priority=item["priority"],
                reason=item["reason"],
                status=status,
                note=note,
                related_requirement=item["relatedRequirementId"],
                related_field=item["relatedField"],
                classification=classification,
                evidence=evidence,
            )
        )
    return tuple(exported)


def prepare_project_document(
    request: DocumentExportRequest,
) -> ProjectDocumentContent:
    """Re-verify source analysis and reconcile user edits and resolutions."""
    project_description = request["projectDescription"]
    supplied_analysis = request["analysis"]
    resolutions = request.get("resolutions")
    try:
        verified_analysis = reverify_analysis(project_description, supplied_analysis)
        synchronized_analysis = build_synchronized_baseline(
            project_description,
            supplied_analysis,
            resolutions,
        )
        verified_brief: ProjectBrief = generate_project_brief(
            project_description,
            supplied_analysis,
            resolutions,
        )
        verified_deliverables = generate_deliverables(
            project_description,
            supplied_analysis,
            resolutions,
        )
        verified_questions = generate_clarification_questions(
            project_description,
            supplied_analysis,
            resolutions,
        )
    except (
        VerifiedAnalysisInputError,
        ResolutionInputError,
        BriefSchemaError,
        ValueError,
    ) as error:
        raise DocumentExportDataError(
            "The supplied analysis could not be re-verified."
        ) from error

    original_confirmed_by_id = {
        item["id"]: item for item in verified_analysis["confirmedRequirements"]
    }
    original_unclear_by_id = {
        item["id"]: item for item in verified_analysis["unclearRequirements"]
    }
    synced_confirmed_by_id = {
        item["id"]: item for item in synchronized_analysis["confirmedRequirements"]
    }
    synced_unclear_by_id = {
        item["id"]: item for item in synchronized_analysis["unclearRequirements"]
    }
    synced_missing_by_id = {
        item["id"]: item for item in synchronized_analysis["missingInformation"]
    }

    edited_brief = request["brief"]
    title_is_unchanged = edited_brief["title"] == verified_brief["title"]
    overview_is_unchanged = edited_brief["overview"] == verified_brief["overview"]
    brief_sections = tuple(
        (
            title,
            _brief_items(
                edited_brief[field],
                verified_brief[field],
                original_confirmed_by_id=original_confirmed_by_id,
                original_unclear_by_id=original_unclear_by_id,
                synced_confirmed_by_id=synced_confirmed_by_id,
                synced_unclear_by_id=synced_unclear_by_id,
                synced_missing_by_id=synced_missing_by_id,
            ),
        )
        for field, title in _BRIEF_SECTIONS
    )
    contradictions = tuple(
        DocumentItem(
            text=item["description"],
            classification="Evidence-supported contradiction",
            evidence=tuple(item["evidence"]),
            note=item["reason"],
        )
        for item in verified_analysis["contradictions"]
    )

    return ProjectDocumentContent(
        project_description=project_description,
        title=_display_text(edited_brief["title"]),
        title_note=(
            None
            if title_is_unchanged
            else "User-edited title - not verified against the original request."
        ),
        overview=_display_text(edited_brief["overview"]),
        overview_note=(
            None
            if overview_is_unchanged
            else "User-edited overview - not verified against the original request."
        ),
        brief_sections=brief_sections,
        contradictions=contradictions,
        deliverables=_build_deliverables(
            request["deliverables"],
            verified_deliverables,
            synced_confirmed_by_id=synced_confirmed_by_id,
        ),
        questions=_build_questions(
            request["questions"],
            verified_questions,
            synced_confirmed_by_id=synced_confirmed_by_id,
            synced_missing_by_id=synced_missing_by_id,
        ),
    )


def safe_document_filename(title: str, extension: str) -> str:
    """Return a short ASCII filename without user-controlled path characters."""
    normalized = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode()
    slug = re.sub(r"[^a-zA-Z0-9]+", "-", normalized).strip("-").lower()[:64]
    slug = slug.rstrip("-") or "project-brief"
    return f"briefready-{slug}.{extension}"


def _clean_text(value: str) -> str:
    return "".join(
        character
        for character in value
        if character in "\t\n\r" or unicodedata.category(character) != "Cc"
    )


def _pdf_paragraph(text: str, style: Any) -> Any:
    from xml.sax.saxutils import escape

    from reportlab.platypus import Paragraph

    escaped_lines = [
        escape(_clean_text(line)) or " "
        for line in text.splitlines()
    ]
    return Paragraph("<br/>".join(escaped_lines) or " ", style)


def _register_pdf_fonts() -> Tuple[str, str, str]:
    import reportlab
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont

    font_directory = Path(reportlab.__file__).resolve().parent / "fonts"
    regular_path = font_directory / "Vera.ttf"
    bold_path = font_directory / "VeraBd.ttf"
    italic_path = font_directory / "VeraIt.ttf"
    if not regular_path.is_file() or not bold_path.is_file() or not italic_path.is_file():
        raise RuntimeError("The PDF typography resources are unavailable.")

    if "BriefReady-Regular" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("BriefReady-Regular", str(regular_path)))
        pdfmetrics.registerFont(TTFont("BriefReady-Bold", str(bold_path)))
        pdfmetrics.registerFont(TTFont("BriefReady-Italic", str(italic_path)))
        pdfmetrics.registerFontFamily(
            "BriefReady-Regular",
            normal="BriefReady-Regular",
            bold="BriefReady-Bold",
            italic="BriefReady-Italic",
            boldItalic="BriefReady-Bold",
        )
    return "BriefReady-Regular", "BriefReady-Bold", "BriefReady-Italic"


def _append_pdf_item(story: List[Any], item: DocumentItem, styles: Any) -> None:
    story.append(
        _pdf_paragraph(
            f"- [{item.classification}] {item.text}",
            styles["BriefReadyBody"],
        )
    )
    if item.note:
        story.append(_pdf_paragraph(item.note, styles["BriefReadySmall"]))
    for quote in item.evidence:
        story.append(
            _pdf_paragraph(
                f"{item.evidence_label}: {quote}",
                styles["BriefReadyEvidence"],
            )
        )
    from reportlab.platypus import Spacer

    story.append(Spacer(1, 5))


def _append_pdf_section(
    story: List[Any],
    title: str,
    items: Sequence[DocumentItem],
    styles: Any,
    empty_message: str,
) -> None:
    story.append(_pdf_paragraph(title, styles["BriefReadyHeading"]))
    if not items:
        story.append(_pdf_paragraph(empty_message, styles["BriefReadyBody"]))
        return
    for item in items:
        _append_pdf_item(story, item, styles)


def _pdf_page_chrome(canvas: Any, document: Any) -> None:
    from reportlab.lib import colors
    from reportlab.lib.units import inch

    canvas.saveState()
    canvas.setFont("BriefReady-Regular", 8)
    canvas.setFillColor(colors.HexColor("#202020"))
    canvas.drawString(document.leftMargin, 0.48 * inch, "BRIEFREADY | PROJECT BRIEF")
    canvas.drawRightString(
        document.pagesize[0] - document.rightMargin,
        0.48 * inch,
        f"Page {document.page}",
    )
    canvas.setStrokeColor(colors.HexColor("#202020"))
    canvas.setLineWidth(0.6)
    canvas.line(
        document.leftMargin,
        0.62 * inch,
        document.pagesize[0] - document.rightMargin,
        0.62 * inch,
    )
    canvas.restoreState()


def generate_pdf_document(content: ProjectDocumentContent) -> Tuple[bytes, str]:
    """Render a multipage PDF in memory with repeating page numbers."""
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_LEFT
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        LongTable,
        PageBreak,
        SimpleDocTemplate,
        TableStyle,
    )

    regular_font, bold_font, italic_font = _register_pdf_fonts()
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "BriefReadyTitle",
            parent=styles["Title"],
            fontName=bold_font,
            fontSize=24,
            leading=29,
            alignment=TA_LEFT,
            textColor=colors.HexColor("#202020"),
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            "BriefReadyHeading",
            parent=styles["Heading2"],
            fontName=bold_font,
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#202020"),
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "BriefReadyBody",
            parent=styles["BodyText"],
            fontName=regular_font,
            fontSize=9.5,
            leading=14,
            textColor=colors.HexColor("#202020"),
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            "BriefReadySmall",
            parent=styles["BodyText"],
            fontName=regular_font,
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#555555"),
            leftIndent=10,
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            "BriefReadyEvidence",
            parent=styles["BodyText"],
            fontName=italic_font,
            fontSize=8.5,
            leading=12,
            textColor=colors.HexColor("#202020"),
            leftIndent=12,
            borderColor=colors.HexColor("#B9DDBD"),
            borderWidth=2,
            borderPadding=5,
            spaceBefore=3,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            "BriefReadyTableCell",
            parent=styles["BriefReadyBody"],
            fontSize=8,
            leading=11,
            spaceAfter=0,
        )
    )

    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=0.72 * inch,
        leftMargin=0.72 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.82 * inch,
        title=_clean_text(content.title),
        author="BriefReady",
    )
    story: List[Any] = [
        _pdf_paragraph("BRIEFREADY", styles["BriefReadySmall"]),
        _pdf_paragraph(content.title, styles["BriefReadyTitle"]),
    ]
    if content.title_note:
        story.append(_pdf_paragraph(content.title_note, styles["BriefReadySmall"]))
    story.extend(
        [
            _pdf_paragraph("Project overview", styles["BriefReadyHeading"]),
            _pdf_paragraph(content.overview, styles["BriefReadyBody"]),
        ]
    )
    if content.overview_note:
        story.append(_pdf_paragraph(content.overview_note, styles["BriefReadySmall"]))
    _append_pdf_section(
        story,
        "Original project request",
        [
            DocumentItem(
                text=content.project_description,
                classification="Client-provided source",
            )
        ],
        styles,
        _TO_BE_CONFIRMED,
    )

    for title, items in content.brief_sections:
        if title in {"Constraints", "Deadlines"} and not items:
            continue
        empty_message = (
            "To be confirmed"
            if title in {"Project objectives", "Acceptance criteria"}
            else f"No {title.lower()} identified in the current brief."
        )
        _append_pdf_section(story, title, items, styles, empty_message)

    _append_pdf_section(
        story,
        "Contradictions",
        content.contradictions,
        styles,
        "No evidence-supported contradictions identified.",
    )

    story.append(PageBreak())
    story.append(_pdf_paragraph("Deliverables checklist", styles["BriefReadyHeading"]))
    if content.deliverables is None:
        story.append(
            _pdf_paragraph(
                "The deliverables checklist was not generated in this session.",
                styles["BriefReadyBody"],
            )
        )
    elif not content.deliverables:
        story.append(
            _pdf_paragraph(
                "No confirmed deliverables were generated for this analysis.",
                styles["BriefReadyBody"],
            )
        )
    else:
        rows = [
            [
                _pdf_paragraph("Status", styles["BriefReadyTableCell"]),
                _pdf_paragraph("Deliverable", styles["BriefReadyTableCell"]),
                _pdf_paragraph("Source and evidence", styles["BriefReadyTableCell"]),
            ]
        ]
        for item in content.deliverables:
            source_lines = [item.classification]
            if item.source_requirement:
                source_lines.append(f"Requirement: {item.source_requirement}")
            if item.evidence:
                source_lines.append(f"{item.evidence_label}: {item.evidence}")
            deliverable_text = item.title
            if item.description:
                deliverable_text = f"{deliverable_text}\n{item.description}"
            rows.append(
                [
                    _pdf_paragraph(item.status, styles["BriefReadyTableCell"]),
                    _pdf_paragraph(deliverable_text, styles["BriefReadyTableCell"]),
                    _pdf_paragraph("\n".join(source_lines), styles["BriefReadyTableCell"]),
                ]
            )
        table = LongTable(
            rows,
            colWidths=[
                document.width * 0.14,
                document.width * 0.52,
                document.width * 0.34,
            ],
            repeatRows=1,
            splitByRow=1,
            splitInRow=1,
        )
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#F2C94C")),
                    ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#202020")),
                    ("GRID", (0, 0), (-1, -1), 0.7, colors.HexColor("#202020")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 6),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 6),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.append(table)

    story.append(PageBreak())
    story.append(_pdf_paragraph("Clarification questions", styles["BriefReadyHeading"]))
    if content.questions is None:
        story.append(
            _pdf_paragraph(
                "Clarification questions were not generated in this session.",
                styles["BriefReadyBody"],
            )
        )
    elif not content.questions:
        story.append(
            _pdf_paragraph(
                "No clarification questions were generated.",
                styles["BriefReadyBody"],
            )
        )
    else:
        for index, item in enumerate(content.questions, start=1):
            _append_pdf_item(
                story,
                DocumentItem(
                    text=f"{index}. [{item.priority.upper()}] [{item.status}] {item.question}",
                    classification=item.classification,
                    evidence=item.evidence,
                    note=item.reason,
                ),
                styles,
            )
            if item.related_field or item.related_requirement:
                related = item.related_field or item.related_requirement or ""
                story.append(
                    _pdf_paragraph(f"Related to: {related}", styles["BriefReadySmall"])
                )
            if item.note:
                story.append(
                    _pdf_paragraph(f"User note: {item.note}", styles["BriefReadySmall"])
                )

    document.build(
        story,
        onFirstPage=_pdf_page_chrome,
        onLaterPages=_pdf_page_chrome,
    )
    return buffer.getvalue(), safe_document_filename(content.title, "pdf")


def _set_docx_page_number(paragraph: Any) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, end])


def _append_docx_item(document: Any, item: DocumentItem) -> None:
    paragraph = document.add_paragraph(style="List Bullet")
    label = paragraph.add_run(f"[{item.classification}] ")
    label.bold = True
    paragraph.add_run(_display_text(item.text))
    for quote in item.evidence:
        evidence = document.add_paragraph()
        evidence.paragraph_format.left_indent = 228600
        evidence_run = evidence.add_run(f"{item.evidence_label}: {quote}")
        evidence_run.italic = True
    if item.note:
        for note_line in item.note.splitlines():
            note = document.add_paragraph(note_line)
            note.paragraph_format.left_indent = 228600


def _append_docx_section(
    document: Any,
    title: str,
    items: Sequence[DocumentItem],
    empty_message: str,
) -> None:
    document.add_heading(title, level=1)
    if not items:
        document.add_paragraph(empty_message)
        return
    for item in items:
        _append_docx_item(document, item)


def _shade_docx_cell(cell: Any, fill: str) -> None:
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    properties = cell._tc.get_or_add_tcPr()
    shading = OxmlElement("w:shd")
    shading.set(qn("w:fill"), fill)
    properties.append(shading)


def generate_docx_document(content: ProjectDocumentContent) -> Tuple[bytes, str]:
    """Render an editable Word document in memory."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
    from docx.shared import Inches, Pt
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn

    document = Document()
    section = document.sections[0]
    section.top_margin = Inches(0.7)
    section.bottom_margin = Inches(0.7)
    section.left_margin = Inches(0.75)
    section.right_margin = Inches(0.75)

    normal = document.styles["Normal"]
    normal.font.name = "Arial"
    normal.font.size = Pt(10)
    for style_name, size in (("Title", 24), ("Heading 1", 16), ("Heading 2", 12)):
        style = document.styles[style_name]
        style.font.name = "Arial"
        style.font.size = Pt(size)
        style.font.bold = True

    header = section.header.paragraphs[0]
    header.text = "BRIEFREADY | PROJECT BRIEF"
    header.runs[0].bold = True
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.add_run("Page ")
    _set_docx_page_number(footer)

    document.core_properties.title = _clean_text(content.title)
    document.core_properties.author = "BriefReady"
    document.add_heading(_clean_text(content.title), level=0)
    if content.title_note:
        document.add_paragraph(content.title_note)
    document.add_heading("Project overview", level=1)
    document.add_paragraph(_clean_text(content.overview))
    if content.overview_note:
        document.add_paragraph(content.overview_note)
    _append_docx_section(
        document,
        "Original project request",
        [
            DocumentItem(
                text=content.project_description,
                classification="Client-provided source",
            )
        ],
        _TO_BE_CONFIRMED,
    )

    for title, items in content.brief_sections:
        if title in {"Constraints", "Deadlines"} and not items:
            continue
        empty_message = (
            "To be confirmed"
            if title in {"Project objectives", "Acceptance criteria"}
            else f"No {title.lower()} identified in the current brief."
        )
        _append_docx_section(document, title, items, empty_message)

    _append_docx_section(
        document,
        "Contradictions",
        content.contradictions,
        "No evidence-supported contradictions identified.",
    )

    document.add_page_break()
    document.add_heading("Deliverables checklist", level=1)
    if content.deliverables is None:
        document.add_paragraph("The deliverables checklist was not generated in this session.")
    elif not content.deliverables:
        document.add_paragraph("No confirmed deliverables were generated for this analysis.")
    else:
        table = document.add_table(rows=1, cols=3)
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        header_cells = table.rows[0].cells
        for cell, label in zip(header_cells, ("Status", "Deliverable", "Source and evidence")):
            cell.text = label
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP
            _shade_docx_cell(cell, "F2C94C")
            for run in cell.paragraphs[0].runs:
                run.bold = True
        header_properties = table.rows[0]._tr.get_or_add_trPr()
        repeated_header = OxmlElement("w:tblHeader")
        repeated_header.set(qn("w:val"), "true")
        header_properties.append(repeated_header)
        for item in content.deliverables:
            cells = table.add_row().cells
            cells[0].text = item.status
            cells[1].text = item.title
            if item.description:
                cells[1].add_paragraph(item.description)
            source_lines = [item.classification]
            if item.source_requirement:
                source_lines.append(f"Requirement: {item.source_requirement}")
            if item.evidence:
                source_lines.append(f"{item.evidence_label}: {item.evidence}")
            cells[2].text = "\n".join(source_lines)
            for cell in cells:
                cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.TOP

    document.add_page_break()
    document.add_heading("Clarification questions", level=1)
    if content.questions is None:
        document.add_paragraph("Clarification questions were not generated in this session.")
    elif not content.questions:
        document.add_paragraph("No clarification questions were generated.")
    else:
        for item in content.questions:
            paragraph = document.add_paragraph(style="List Number")
            run = paragraph.add_run(
                f"[{item.priority.upper()}] [{item.status}] {item.question}"
            )
            run.bold = True
            document.add_paragraph(item.reason)
            if item.related_field or item.related_requirement:
                related = item.related_field or item.related_requirement or ""
                document.add_paragraph(f"Related to: {related}")
            for quote in item.evidence:
                evidence = document.add_paragraph()
                evidence.paragraph_format.left_indent = Inches(0.25)
                evidence_run = evidence.add_run(f"Evidence: {quote}")
                evidence_run.italic = True
            if item.note:
                document.add_paragraph(f"User note: {item.note}")

    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue(), safe_document_filename(content.title, "docx")
