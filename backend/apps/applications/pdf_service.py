import io
from xml.sax.saxutils import escape

from reportlab.graphics import renderPDF
from reportlab.graphics.barcode import qr
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph

from .models import ApplicationDraft
from .services import _DISCLAIMER, _is_filled, _scheme_display_name

_BRAND_DARK = colors.HexColor("#0B3D2E")
_BRAND_ACCENT = colors.HexColor("#10B981")
_AMBER_BG = colors.HexColor("#FEF3C7")
_AMBER_BORDER = colors.HexColor("#D97706")
_LIGHT_ROW = colors.HexColor("#F3F8F5")
_BORDER = colors.HexColor("#D1DDD6")
_TEXT_DARK = colors.HexColor("#111827")
_TEXT_MUTED = colors.HexColor("#4B5563")


def _safe_text(value) -> str:
    return escape(str(value or "").replace("\r", " ").replace("\n", " ").strip())


def _draw_qr(pdf_canvas, value: str, x: float, y: float, size: float) -> None:
    widget = qr.QrCodeWidget(value)
    bounds = widget.getBounds()
    width = bounds[2] - bounds[0]
    height = bounds[3] - bounds[1]
    drawing = Drawing(
        size,
        size,
        transform=[size / width, 0, 0, size / height, 0, 0],
    )
    drawing.add(widget)
    renderPDF.draw(drawing, pdf_canvas, x, y)


def _draw_wrapped(pdf_canvas, text: str, style: ParagraphStyle, x: float, y_top: float, width: float) -> float:
    para = Paragraph(_safe_text(text), style)
    _, h = para.wrap(width, 200 * mm)
    para.drawOn(pdf_canvas, x, y_top - h)
    return y_top - h


def build_ready_to_apply_pdf(
    *,
    draft: ApplicationDraft,
    quick_fill_url: str,
    expires_at_iso: str,
) -> bytes:
    """Render a 1-page A4 Ready-to-Apply PDF strictly in RAM (zero disk writes)."""
    buffer = io.BytesIO()
    page_w, page_h = A4
    margin = 16 * mm
    content_w = page_w - 2 * margin

    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle(f"KrishiMitra Prep Sheet - {draft.scheme.slug}")

    # Top Header Banner
    banner_h = 26 * mm
    pdf.setFillColor(_BRAND_DARK)
    pdf.rect(0, page_h - banner_h, page_w, banner_h, stroke=0, fill=1)
    pdf.setFillColor(_BRAND_ACCENT)
    pdf.rect(0, page_h - banner_h - 1.5 * mm, page_w, 1.5 * mm, stroke=0, fill=1)

    pdf.setFillColor(colors.white)
    pdf.setFont("Helvetica-Bold", 17)
    pdf.drawString(margin, page_h - 12 * mm, "KrishiMitra AI — Ready-to-Apply Prep Sheet")
    pdf.setFont("Helvetica", 10)
    pdf.setFillColor(colors.HexColor("#D1FAE5"))
    pdf.drawString(
        margin,
        page_h - 19 * mm,
        f"{_scheme_display_name(draft.scheme)}  |  Completion: {draft.completion_percent}%  |  Status: {draft.status.replace('_', ' ')}",
    )

    title_style = ParagraphStyle(
        "SectionTitle",
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=14,
        textColor=_BRAND_DARK,
    )
    body_style = ParagraphStyle(
        "Body",
        fontName="Helvetica",
        fontSize=9,
        leading=12,
        textColor=_TEXT_DARK,
    )
    muted_style = ParagraphStyle(
        "Muted",
        fontName="Helvetica",
        fontSize=8,
        leading=10.5,
        textColor=_TEXT_MUTED,
    )

    # Top Info + QR Hand-off Block
    y = page_h - banner_h - 10 * mm
    qr_size = 34 * mm
    qr_box_x = page_w - margin - qr_size - 4 * mm
    qr_box_y = y - qr_size - 4 * mm

    pdf.setFillColor(_LIGHT_ROW)
    pdf.setStrokeColor(_BORDER)
    pdf.roundRect(margin, qr_box_y, content_w, qr_size + 6 * mm, 3 * mm, stroke=1, fill=1)

    left_w = content_w - qr_size - 16 * mm
    info_y = y - 2 * mm
    info_y = _draw_wrapped(pdf, draft.template.title, title_style, margin + 4 * mm, info_y, left_w)
    info_y -= 2 * mm
    info_y = _draw_wrapped(
        pdf,
        f"Official Portal: {draft.template.official_portal_url or 'Verify on official govt portal'}",
        body_style,
        margin + 4 * mm,
        info_y,
        left_w,
    )
    info_y -= 2 * mm
    info_y = _draw_wrapped(
        pdf,
        "CSC / Cafe Operator: Scan the QR code on the right to open a 1-tap Copy Sheet "
        "(read-only, non-PII fields only).",
        muted_style,
        margin + 4 * mm,
        info_y,
        left_w,
    )
    info_y -= 2 * mm
    _draw_wrapped(
        pdf,
        f"QR Link Expires: {expires_at_iso[:19].replace('T', ' ')} UTC  (revoked if re-exported)",
        muted_style,
        margin + 4 * mm,
        info_y,
        left_w,
    )

    pdf.setFillColor(colors.white)
    pdf.rect(qr_box_x, qr_box_y + 2 * mm, qr_size, qr_size, stroke=1, fill=1)
    _draw_qr(pdf, quick_fill_url, qr_box_x, qr_box_y + 2 * mm, qr_size)

    # Copy-Ready Non-PII Fields Table
    y = qr_box_y - 9 * mm
    y = _draw_wrapped(pdf, "1. Non-PII Application Details (Copy-Ready)", title_style, margin, y, content_w)
    y -= 3 * mm

    label_col_w = 62 * mm
    val_col_w = content_w - label_col_w - 6 * mm
    row_count = 0

    for step in draft.template.steps.all():
        for field in step.field_schema or []:
            raw_val = (draft.answers or {}).get(field["key"], "")
            val_text = ", ".join(raw_val) if isinstance(raw_val, list) else (str(raw_val) if _is_filled(raw_val) else "— (Not filled yet)")
            label_para = Paragraph(_safe_text(field["label"]), body_style)
            val_para = Paragraph(_safe_text(val_text), body_style)
            _, lh = label_para.wrap(label_col_w, 40 * mm)
            _, vh = val_para.wrap(val_col_w, 40 * mm)
            row_h = max(lh, vh, 5 * mm) + 3.5 * mm

            if y - row_h < 62 * mm:
                break

            if row_count % 2 == 0:
                pdf.setFillColor(_LIGHT_ROW)
                pdf.rect(margin, y - row_h, content_w, row_h, stroke=0, fill=1)
            pdf.setStrokeColor(_BORDER)
            pdf.line(margin, y - row_h, margin + content_w, y - row_h)

            label_para.drawOn(pdf, margin + 2 * mm, y - row_h + 2 * mm)
            val_para.drawOn(pdf, margin + label_col_w + 4 * mm, y - row_h + 2 * mm)
            y -= row_h
            row_count += 1

    # Physical Documents Checklist
    y -= 8 * mm
    y = _draw_wrapped(pdf, "2. Documents to Carry Physically to CSC / Bank / Office", title_style, margin, y, content_w)
    y -= 3 * mm

    for step in draft.template.steps.all():
        for doc in step.documents_to_carry or []:
            if y < 40 * mm:
                break
            is_ready = bool((draft.checklist_state or {}).get(doc, False))
            marker = "[READY]" if is_ready else "[CARRY]"
            marker_color = _BRAND_DARK if is_ready else _AMBER_BORDER

            pdf.setFont("Helvetica-Bold", 8.5)
            pdf.setFillColor(marker_color)
            pdf.drawString(margin + 2 * mm, y - 3.5 * mm, marker)

            doc_para = Paragraph(_safe_text(doc), body_style)
            _, dh = doc_para.wrap(content_w - 22 * mm, 30 * mm)
            doc_para.drawOn(pdf, margin + 19 * mm, y - dh)
            y -= max(dh, 5 * mm) + 2.5 * mm

    # Bottom Disclaimer Banner
    box_h = 20 * mm
    box_y = 14 * mm
    pdf.setFillColor(_AMBER_BG)
    pdf.setStrokeColor(_AMBER_BORDER)
    pdf.roundRect(margin, box_y, content_w, box_h, 2.5 * mm, stroke=1, fill=1)

    disc_style = ParagraphStyle(
        "Disclaimer",
        fontName="Helvetica",
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#78350F"),
    )
    disc_para = Paragraph(f"<b>IMPORTANT NOTICE:</b> {_safe_text(_DISCLAIMER)}", disc_style)
    _, dh = disc_para.wrap(content_w - 8 * mm, box_h)
    disc_para.drawOn(pdf, margin + 4 * mm, box_y + (box_h - dh) / 2)

    pdf.showPage()
    pdf.save()
    return buffer.getvalue()