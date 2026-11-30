
import asyncio

import httpx

from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from langgraph.checkpoint.postgres import PostgresSaver

from app.main import app
from app.database.connection import database_url, SessionLocal, get_db
from app.database.models import Workflow


def test_workflow_recovery_endpoint():
    calls = {"first": 0, "flaky": 0, "final": 0}

    def first_node(state: dict) -> dict:
        calls["first"] += 1
        return {"first_done": True}

    def flaky_node(state: dict) -> dict:
        calls["flaky"] += 1

        if calls["flaky"] == 1:
            raise RuntimeError("Simulated recovery failure")

        return {"flaky_done": True}

    def final_node(state: dict) -> dict:
        calls["final"] += 1
        return {
            "final_report": "NEXUS AI recovery integration test passed.",
            "verification_result": {
                "status": "passed"
            },
            "approval_status": "approved",
            "analysis_results": {},
            "recommendations": {}
        }

    builder = StateGraph(dict)

    builder.add_node("first", first_node)
    builder.add_node(
        "flaky",
        flaky_node,
        retry_policy=RetryPolicy(
            max_attempts=1,
            retry_on=(RuntimeError,)
        )
    )
    builder.add_node("final", final_node)

    builder.add_edge(START, "first")
    builder.add_edge("first", "flaky")
    builder.add_edge("flaky", "final")
    builder.add_edge("final", END)

    checkpoint_url = database_url.set(
        drivername="postgresql"
    ).render_as_string(hide_password=False)

    db = SessionLocal()

    had_original_graph = hasattr(app.state, "nexus_graph")
    original_graph = getattr(app.state, "nexus_graph", None)
    original_overrides = app.dependency_overrides.copy()

    workflow = None

    try:
        workflow = Workflow(
            objective="Test NEXUS AI workflow recovery endpoint",
            status="pending"
        )

        db.add(workflow)
        db.commit()
        db.refresh(workflow)

        config = {
            "configurable": {
                "thread_id": str(workflow.id)
            }
        }

        with PostgresSaver.from_conn_string(checkpoint_url) as checkpointer:
            checkpointer.setup()
            graph = builder.compile(checkpointer=checkpointer)

            try:
                graph.invoke({}, config=config)
                raise AssertionError("Expected the simulated failure.")
            except RuntimeError as error:
                assert str(error) == "Simulated recovery failure"

            saved_state = graph.get_state(config)

            assert saved_state.values["first_done"] is True
            assert saved_state.next == ("flaky",)

            workflow.status = "failed"
            db.commit()

            app.state.nexus_graph = graph

            def override_get_db():
                yield db

            app.dependency_overrides[get_db] = override_get_db

            async def call_recovery_endpoint():
                transport = httpx.ASGITransport(app=app)

                async with httpx.AsyncClient(
                    transport=transport,
                    base_url="http://testserver"
                ) as client:
                    return await client.post(
                        f"/workflows/{workflow.id}/recover"
                    )

            response = asyncio.run(call_recovery_endpoint())

            assert response.status_code == 200, response.text

            response_data = response.json()

            assert response_data["status"] == "completed"
            assert response_data["report"] == (
                "NEXUS AI recovery integration test passed."
            )

            assert calls["first"] == 1
            assert calls["flaky"] == 2
            assert calls["final"] == 1

            db.refresh(workflow)
            assert workflow.status == "completed"

            from sqlalchemy import select
            from app.database.models import Report

            report = db.scalars(
                select(Report).where(
                    Report.workflow_id == workflow.id
                )
            ).first()

            assert report is not None
            assert report.content == (
                "NEXUS AI recovery integration test passed."
            )

        print("FASTAPI RECOVERY ENDPOINT: PASSED")
        print("Temporary workflow recovered successfully.")
        print("Successful node was not rerun.")
        print("Failed node resumed from PostgreSQL checkpoint.")
        print("Final report saved successfully.")

    finally:
        app.dependency_overrides.clear()
        app.dependency_overrides.update(original_overrides)

        if had_original_graph:
            app.state.nexus_graph = original_graph
        elif hasattr(app.state, "nexus_graph"):
            delattr(app.state, "nexus_graph")

        if workflow is not None:
            db.rollback()

            workflow_to_delete = db.get(Workflow, workflow.id)

            if workflow_to_delete:
                db.delete(workflow_to_delete)
                db.commit()

        db.close()
