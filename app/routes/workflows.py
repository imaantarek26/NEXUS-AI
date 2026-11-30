
from io import BytesIO
from datetime import datetime, timezone

import pandas as pd

from fastapi import (
    APIRouter,
    Depends,
    File,
    HTTPException,
    UploadFile,
    Request,
)
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from langgraph.types import Command

from app.database.connection import get_db
from app.database.models import Workflow, AgentExecution, Report
from app.schemas import WorkflowCreate, WorkflowUpdate, WorkflowResponse


router = APIRouter(
    prefix="/workflows",
    tags=["Workflows"]
)


# --------------------------------------------------
# APPROVAL REQUEST MODEL
# --------------------------------------------------

class ApprovalDecision(BaseModel):
    approved: bool
    feedback: str = ""


# --------------------------------------------------
# HELPERS
# --------------------------------------------------

def get_graph_config(workflow_id: int) -> dict:
    return {
        "configurable": {
            "thread_id": str(workflow_id)
        }
    }


def get_or_create_execution(
    db: Session,
    workflow_id: int,
    agent_name: str
):
    statement = (
        select(AgentExecution)
        .where(
            AgentExecution.workflow_id == workflow_id,
            AgentExecution.agent_name == agent_name
        )
        .order_by(AgentExecution.id.desc())
    )

    return db.scalars(statement).first()


def save_agent_executions(
    db: Session,
    workflow: Workflow,
    result: dict
):
    agent_outputs = [
        ("Orchestrator", "plan"),
        ("Research", "research_results"),
        ("Data Analyst", "analysis_results"),
        ("Strategy", "recommendations"),
        ("Verification", "verification_result"),
    ]

    execution_time = datetime.now(timezone.utc)

    for agent_name, state_key in agent_outputs:
        output = result.get(state_key)

        if output is None or output == {} or output == []:
            continue

        execution = get_or_create_execution(
            db,
            workflow.id,
            agent_name
        )

        if execution is None:
            execution = AgentExecution(
                workflow_id=workflow.id,
                agent_name=agent_name,
                started_at=execution_time
            )
            db.add(execution)

        execution.status = "completed"
        execution.input_data = {
            "objective": workflow.objective
        }
        execution.output_data = {
            state_key: output
        }
        execution.completed_at = execution_time
        execution.error_message = None


def save_report_and_execution(
    db: Session,
    workflow: Workflow,
    result: dict
):
    final_report = result.get("final_report", "")

    if not final_report:
        return

    execution_time = datetime.now(timezone.utc)

    reporting_execution = get_or_create_execution(
        db,
        workflow.id,
        "Reporting"
    )

    if reporting_execution is None:
        reporting_execution = AgentExecution(
            workflow_id=workflow.id,
            agent_name="Reporting",
            started_at=execution_time
        )
        db.add(reporting_execution)

    reporting_execution.status = "completed"
    reporting_execution.input_data = {
        "objective": workflow.objective
    }
    reporting_execution.output_data = {
        "report_generated": True
    }
    reporting_execution.completed_at = execution_time
    reporting_execution.error_message = None

    statement = (
        select(Report)
        .where(Report.workflow_id == workflow.id)
        .order_by(Report.id.desc())
    )

    existing_report = db.scalars(statement).first()

    if existing_report:
        existing_report.content = final_report
        existing_report.title = "NEXUS AI Executive Business Report"
        existing_report.format = "markdown"

    else:
        db.add(
            Report(
                workflow_id=workflow.id,
                title="NEXUS AI Executive Business Report",
                content=final_report,
                format="markdown"
            )
        )


def save_approval_execution(
    db: Session,
    workflow: Workflow,
    approval_request: dict
):
    execution = get_or_create_execution(
        db,
        workflow.id,
        "Approval"
    )

    if execution is None:
        execution = AgentExecution(
            workflow_id=workflow.id,
            agent_name="Approval",
            started_at=datetime.now(timezone.utc)
        )
        db.add(execution)

    execution.status = "pending"
    execution.input_data = {
        "objective": workflow.objective
    }
    execution.output_data = approval_request
    execution.completed_at = None
    execution.error_message = None



def process_graph_result(
    db: Session,
    workflow: Workflow,
    result: dict
):
    if not isinstance(result, dict):
        raise ValueError("Workflow result must be a dictionary.")

    try:
        save_agent_executions(
            db,
            workflow,
            result
        )

        interrupts = result.get("__interrupt__", ())

        # Human approval is still required.
        if interrupts:
            approval_request = interrupts[0].value

            workflow.status = "pending_approval"

            save_approval_execution(
                db,
                workflow,
                approval_request
            )

            db.commit()

            return {
                "workflow_id": workflow.id,
                "status": "pending_approval",
                "approval_status": "pending",
                "approval_required": True,
                "approval_request": approval_request,
                "analysis": result.get("analysis_results", {}),
                "recommendations": result.get("recommendations", {}),
                "verification": result.get("verification_result", {}),
                "report": None,
                "errors": result.get("errors", [])
            }

        # Determine the actual workflow outcome.
        final_report = result.get("final_report", "")
        verification = result.get("verification_result", {})

        if not isinstance(verification, dict):
            verification = {}

        errors = result.get("errors", [])

        if not isinstance(errors, list):
            errors = [str(errors)]

        # Report generation requires successful verification
        # and explicit human approval.
        if (
            final_report
            and verification.get("status") == "passed"
            and result.get("approval_status") == "approved"
        ):
            workflow.status = "completed"

            save_report_and_execution(
                db,
                workflow,
                result
            )

        elif (
            result.get("status") == "rejected"
            or result.get("approval_status") == "rejected"
        ):
            workflow.status = "rejected"

        else:
            workflow.status = "failed"

        db.commit()

        return {
            "workflow_id": workflow.id,
            "status": workflow.status,
            "analysis": result.get("analysis_results", {}),
            "recommendations": result.get("recommendations", {}),
            "verification": verification,
            "report": (
                final_report
                if workflow.status == "completed"
                else None
            ),
            "errors": errors
        }

    except Exception:
        db.rollback()
        raise



# --------------------------------------------------
# 1. CREATE WORKFLOW
# --------------------------------------------------

@router.post("/", response_model=WorkflowResponse, status_code=201)
def create_workflow(
    workflow_data: WorkflowCreate,
    db: Session = Depends(get_db)
):
    new_workflow = Workflow(
        objective=workflow_data.objective,
        status="pending"
    )

    db.add(new_workflow)
    db.commit()
    db.refresh(new_workflow)

    return new_workflow


# --------------------------------------------------
# 2. GET WORKFLOWS
# --------------------------------------------------

@router.get("/")
def get_workflows(
    page: int = 1,
    page_size: int = 10,
    status: str | None = None,
    sort_by: str = "created_at",
    sort_order: str = "desc",
    db: Session = Depends(get_db)
):
    if page < 1:
        raise HTTPException(
            status_code=400,
            detail="Page must be greater than 0."
        )

    if page_size < 1 or page_size > 100:
        raise HTTPException(
            status_code=400,
            detail="Page size must be between 1 and 100."
        )

    allowed_statuses = [
        "pending",
        "pending_approval",
        "approved",
        "completed",
        "rejected",
        "failed"
    ]

    if status is not None and status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid workflow status."
        )

    allowed_sort_fields = [
        "created_at",
        "updated_at",
        "id"
    ]

    if sort_by not in allowed_sort_fields:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort field."
        )

    if sort_order not in ["asc", "desc"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid sort order."
        )

    query = db.query(Workflow)

    if status is not None:
        query = query.filter(
            Workflow.status == status
        )

    total_workflows = query.count()

    sort_column = getattr(Workflow, sort_by)

    if sort_order == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    offset = (page - 1) * page_size

    workflows = (
        query
        .offset(offset)
        .limit(page_size)
        .all()
    )

    total_pages = (
        total_workflows + page_size - 1
    ) // page_size

    return {
        "page": page,
        "page_size": page_size,
        "total_workflows": total_workflows,
        "total_pages": total_pages,
        "sort_by": sort_by,
        "sort_order": sort_order,
        "workflows": workflows
    }


# --------------------------------------------------
# 3. RUN WORKFLOW WITH CSV
# --------------------------------------------------

@router.post("/{workflow_id}/run")
async def run_workflow_with_csv(
    workflow_id: int,
    request: Request,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    if workflow.status != "pending":
        raise HTTPException(
            status_code=400,
            detail="Only pending workflows can be started."
        )

    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a CSV file."
        )

    contents = await file.read()

    try:
        df = pd.read_csv(BytesIO(contents))
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Unable to read the uploaded CSV file."
        )

    if df.empty:
        raise HTTPException(
            status_code=400,
            detail="The uploaded CSV file is empty."
        )

    if "category" not in df.columns:
        raise HTTPException(
            status_code=400,
            detail="CSV must contain a category column."
        )

    complaints_data = (
        df.astype(object)
        .where(pd.notna(df), None)
        .to_dict(orient="records")
    )

    config = get_graph_config(workflow.id)

    graph = request.app.state.nexus_graph

    try:
        result = graph.invoke(
            {
                "workflow_id": workflow.id,
                "objective": workflow.objective,
                "complaints_data": complaints_data
            },
            config=config
        )

        return process_graph_result(
            db,
            workflow,
            result
        )

    except HTTPException:
        raise

    except Exception as exc:
        db.rollback()

        workflow = db.get(Workflow, workflow_id)
        workflow.status = "failed"

        execution = AgentExecution(
            workflow_id=workflow.id,
            agent_name="Workflow",
            status="failed",
            input_data={
                "objective": workflow.objective
            },
            error_message=str(exc),
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc)
        )

        db.add(execution)
        db.commit()

        raise HTTPException(
            status_code=500,
            detail="Workflow execution failed. Check execution history and use the recovery endpoint."
        )


# --------------------------------------------------
# 4. RECOVER FAILED WORKFLOW
# --------------------------------------------------

@router.post("/{workflow_id}/recover")
def recover_workflow(
    workflow_id: int,
    request: Request,
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    if workflow.status != "failed":
        raise HTTPException(
            status_code=400,
            detail="Only failed workflows can be recovered."
        )

    graph = request.app.state.nexus_graph

    config = get_graph_config(workflow.id)

    # ----------------------------------------------
    # CHECKPOINT VALIDATION
    # ----------------------------------------------

    try:
        checkpoint_state = graph.get_state(config)

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve the workflow checkpoint."
        )

    if not checkpoint_state.config:
        raise HTTPException(
            status_code=404,
            detail="No saved checkpoint exists for this workflow."
        )

    checkpoint_id = (
        checkpoint_state.config
        .get("configurable", {})
        .get("checkpoint_id")
    )

    if not checkpoint_id:
        raise HTTPException(
            status_code=404,
            detail="No valid checkpoint was found for this workflow."
        )

    # ----------------------------------------------
    # CHECK FOR INTERRUPTED APPROVAL
    # ----------------------------------------------

    if checkpoint_state.interrupts:
        raise HTTPException(
            status_code=409,
            detail="Workflow is interrupted for human approval. Use the approval endpoint instead."
        )

    # ----------------------------------------------
    # CHECK FOR PENDING GRAPH TASKS
    # ----------------------------------------------

    if not checkpoint_state.next:
        saved_values = checkpoint_state.values or {}

        if saved_values.get("final_report"):
            result = saved_values

            return process_graph_result(
                db,
                workflow,
                result
            )

        raise HTTPException(
            status_code=409,
            detail="The checkpoint has no pending tasks to resume. Manual investigation is required."
        )

    # ----------------------------------------------
    # RESUME FROM CHECKPOINT
    # ----------------------------------------------

    try:
        result = graph.invoke(
            None,
            config=config
        )

        return process_graph_result(
            db,
            workflow,
            result
        )

    except HTTPException:
        raise

    except Exception as exc:
        db.rollback()

        workflow = db.get(Workflow, workflow_id)
        workflow.status = "failed"

        execution = AgentExecution(
            workflow_id=workflow.id,
            agent_name="Recovery",
            status="failed",
            input_data={
                "checkpoint_id": checkpoint_id
            },
            error_message=str(exc),
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc)
        )

        db.add(execution)
        db.commit()

        raise HTTPException(
            status_code=500,
            detail="Workflow recovery failed. The latest checkpoint has been preserved."
        )


# --------------------------------------------------
# 5. APPROVE OR REJECT WORKFLOW
# --------------------------------------------------

@router.post("/{workflow_id}/approval")

def approve_or_reject_workflow(
    workflow_id: int,
    decision: ApprovalDecision,
    request: Request,
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    if workflow.status != "pending_approval":
        raise HTTPException(
            status_code=400,
            detail="This workflow is not awaiting approval."
        )

    config = get_graph_config(workflow.id)

    resume_data = {
        "approved": decision.approved,
        "feedback": decision.feedback
    }

    graph = request.app.state.nexus_graph

    try:
        result = graph.invoke(
            Command(resume=resume_data),
            config=config
        )

    except Exception as exc:
        db.rollback()

        workflow = db.get(Workflow, workflow_id)
        workflow.status = "failed"

        execution = AgentExecution(
            workflow_id=workflow.id,
            agent_name="Approval",
            status="failed",
            input_data=resume_data,
            error_message=str(exc),
            started_at=datetime.now(timezone.utc),
            completed_at=datetime.now(timezone.utc)
        )

        db.add(execution)
        db.commit()

        raise HTTPException(
            status_code=500,
            detail="Unable to resume workflow after approval."
        )

    approval_execution = get_or_create_execution(
        db,
        workflow.id,
        "Approval"
    )

    execution_time = datetime.now(timezone.utc)

    approval_status = result.get(
        "approval_status",
        "approved" if decision.approved else "rejected"
    )

    if approval_execution:
        approval_execution.status = approval_status
        approval_execution.output_data = resume_data
        approval_execution.completed_at = execution_time
        approval_execution.error_message = None

    if not decision.approved:
        workflow.status = "rejected"

    else:
        save_agent_executions(
            db,
            workflow,
            result
        )

        final_report = result.get("final_report", "")

        if final_report:
            workflow.status = "completed"

            save_report_and_execution(
                db,
                workflow,
                result
            )

        else:
            workflow.status = "failed"

    db.commit()

    final_report = result.get("final_report", "")

    return {
        "workflow_id": workflow.id,
        "status": workflow.status,
        "approval_status": approval_status,
        "feedback": decision.feedback,
        "report": final_report,
        "report_generated": bool(final_report),
        "message": (
            "Recommendations approved successfully."
            if decision.approved and final_report
            else (
                "Recommendations rejected. No report was generated."
                if not decision.approved
                else "Approval completed, but report generation failed."
            )
        )
    }


# --------------------------------------------------
# 6. GET WORKFLOW DETAILS
# --------------------------------------------------

@router.get("/{workflow_id}")
def get_workflow_details(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    return {
        "id": workflow.id,
        "objective": workflow.objective,
        "status": workflow.status,
        "created_at": workflow.created_at,
        "updated_at": workflow.updated_at
    }


# --------------------------------------------------
# 7. GET AGENT EXECUTION HISTORY
# --------------------------------------------------

@router.get("/{workflow_id}/executions")
def get_workflow_executions(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    statement = (
        select(AgentExecution)
        .where(
            AgentExecution.workflow_id == workflow_id
        )
        .order_by(AgentExecution.id.asc())
    )

    executions = db.scalars(statement).all()

    return {
        "workflow_id": workflow_id,
        "total_executions": len(executions),
        "executions": [
            {
                "id": execution.id,
                "agent_name": execution.agent_name,
                "status": execution.status,
                "input_data": execution.input_data,
                "output_data": execution.output_data,
                "started_at": execution.started_at,
                "completed_at": execution.completed_at,
                "error_message": execution.error_message
            }
            for execution in executions
        ]
    }


# --------------------------------------------------
# 8. GET WORKFLOW REPORTS
# --------------------------------------------------

@router.get("/{workflow_id}/reports")
def get_workflow_reports(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    statement = (
        select(Report)
        .where(
            Report.workflow_id == workflow_id
        )
        .order_by(Report.id.desc())
    )

    reports = db.scalars(statement).all()

    return {
        "workflow_id": workflow_id,
        "total_reports": len(reports),
        "reports": [
            {
                "id": report.id,
                "title": report.title,
                "content": report.content,
                "format": report.format,
                "created_at": report.created_at
            }
            for report in reports
        ]
    }


# --------------------------------------------------
# 9. UPDATE WORKFLOW
# --------------------------------------------------

@router.put("/{workflow_id}")
def update_workflow(
    workflow_id: int,
    workflow_data: WorkflowUpdate,
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    if workflow.status == "pending_approval":
        raise HTTPException(
            status_code=400,
            detail="Cannot update a workflow awaiting approval."
        )

    workflow.objective = workflow_data.objective

    db.commit()
    db.refresh(workflow)

    return {
        "message": "Workflow updated successfully.",
        "workflow": {
            "id": workflow.id,
            "objective": workflow.objective,
            "status": workflow.status,
            "updated_at": workflow.updated_at
        }
    }


# --------------------------------------------------
# 10. DELETE WORKFLOW
# --------------------------------------------------

@router.delete("/{workflow_id}")
def delete_workflow(
    workflow_id: int,
    db: Session = Depends(get_db)
):
    workflow = db.get(Workflow, workflow_id)

    if not workflow:
        raise HTTPException(
            status_code=404,
            detail="Workflow not found."
        )

    db.delete(workflow)
    db.commit()

    return {
        "message": "Workflow and associated records deleted successfully.",
        "deleted_workflow_id": workflow_id
    }
