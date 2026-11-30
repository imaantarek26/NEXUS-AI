
from io import BytesIO
import re

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle,
)
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    HRFlowable,
)


def generate_pdf(markdown_content: str) -> BytesIO:
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
        title="NEXUS AI Executive Business Report",
        author="NEXUS AI",
    )

    styles = getSampleStyleSheet()

    styles.add(ParagraphStyle(
        name="ReportTitle",
        parent=styles["Title"],
        fontSize=20,
        leading=26,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#159BD7"),
        spaceAfter=20,
    ))

    styles.add(ParagraphStyle(
        name="SectionHeading",
        parent=styles["Heading2"],
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#159BD7"),
        spaceBefore=14,
        spaceAfter=8,
    ))

    styles.add(ParagraphStyle(
        name="ReportBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=14,
        spaceAfter=7,
    ))

    story = []

    for line in markdown_content.splitlines():
        line = line.strip()

        if not line:
            story.append(Spacer(1, 4))
            continue

        if line == "---":
            story.append(HRFlowable(
                width="100%",
                thickness=1,
                color=colors.lightgrey
            ))
            story.append(Spacer(1, 8))
            continue

        if line.startswith("# "):
            text = line[2:]
            story.append(Paragraph(text, styles["ReportTitle"]))

        elif line.startswith("## "):
            text = line[3:]
            story.append(Paragraph(text, styles["SectionHeading"]))

        elif line.startswith("### "):
            text = line[4:]
            story.append(Paragraph(text, styles["Heading3"]))

        else:
            text = line

            # Convert basic Markdown formatting to ReportLab markup.
            text = re.sub(r"\*\*(.*?)\*\*", r"<b>\1</b>", text)
            text = re.sub(r"\*(.*?)\*", r"<i>\1</i>", text)

            # Escape characters that have special meaning in XML.
            text = (
                text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )

            # Restore the bold and italic tags.
            text = text.replace("&lt;b&gt;", "<b>")
            text = text.replace("&lt;/b&gt;", "</b>")
            text = text.replace("&lt;i&gt;", "<i>")
            text = text.replace("&lt;/i&gt;", "</i>")

            story.append(Paragraph(text, styles["ReportBody"]))

    document.build(story)

    buffer.seek(0)
    return buffer
