
from fastapi import APIRouter, Depends, HTTPException, Response 
from sqlalchemy.orm import Session
from app.services.pdf_generator import generate_pdf
from app.database.connection import get_db
from app.database.models import Report


router = APIRouter(
    prefix="/reports",
    tags=["Reports"]
)


@router.get("/{report_id}")
def get_report(
    report_id: int,
    db: Session = Depends(get_db)
):
    report = db.get(Report, report_id)

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found."
        )

    return {
        "id": report.id,
        "workflow_id": report.workflow_id,
        "title": report.title,
        "content": report.content,
        "format": report.format,
        "created_at": report.created_at
    }

@router.get("/{report_id}/download/pdf")
def download_report_pdf(
    report_id: int,
    db: Session = Depends(get_db)
):
    report = db.get(Report, report_id)

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found."
        )

    pdf_buffer = generate_pdf(report.content)

    filename = f"nexus_ai_report_{report.id}.pdf"

    return Response(
        content=pdf_buffer.getvalue(),
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )

@router.get("/{report_id}/download")
def download_report(
    report_id: int,
    db: Session = Depends(get_db)
):
    report = db.get(Report, report_id)

    if not report:
        raise HTTPException(
            status_code=404,
            detail="Report not found."
        )

    filename = f"nexus_ai_report_{report.id}.md"

    return Response(
        content=report.content,
        media_type="text/markdown",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"'
        }
    )
