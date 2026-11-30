
from typing import TypedDict
from uuid import uuid4

from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from langgraph.checkpoint.postgres import PostgresSaver

from app.database.connection import database_url


class RecoveryTestState(TypedDict, total=False):
    first_done: bool
    second_done: bool
    final_done: bool


def build_recovery_test_graph(checkpointer, attempts):
    def first_node(state: RecoveryTestState) -> dict:
        attempts["first"] += 1
        return {"first_done": True}

    def flaky_node(state: RecoveryTestState) -> dict:
        attempts["flaky"] += 1

        if attempts["flaky"] == 1:
            raise RuntimeError("Intentional failure for recovery testing.")

        return {"second_done": True}

    def final_node(state: RecoveryTestState) -> dict:
        attempts["final"] += 1
        return {"final_done": True}

    builder = StateGraph(RecoveryTestState)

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

    return builder.compile(checkpointer=checkpointer)


def test_postgres_checkpoint_recovery():
    checkpoint_url = database_url.set(
        drivername="postgresql"
    ).render_as_string(hide_password=False)

    thread_id = f"nexus_recovery_test_{uuid4().hex}"

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }

    attempts = {
        "first": 0,
        "flaky": 0,
        "final": 0
    }

    with PostgresSaver.from_conn_string(checkpoint_url) as checkpointer:
        graph = build_recovery_test_graph(checkpointer, attempts)

        # First execution should fail at the flaky node.
        try:
            graph.invoke({}, config=config)
            raise AssertionError("Expected the test node to fail.")
        except RuntimeError as exc:
            assert "Intentional failure" in str(exc)

        # Confirm the completed first node was checkpointed.
        saved_state = graph.get_state(config)

        assert saved_state.values.get("first_done") is True
        assert "flaky" in saved_state.next

        assert attempts["first"] == 1
        assert attempts["flaky"] == 1
        assert attempts["final"] == 0

        print("INITIAL FAILURE: CONFIRMED")
        print("CHECKPOINT: SAVED")
        print("PENDING NODE:", saved_state.next)

        # Resume execution from the saved checkpoint.
        result = graph.invoke(None, config=config)

        assert result["first_done"] is True
        assert result["second_done"] is True
        assert result["final_done"] is True

        # Confirm completed work was not repeated.
        assert attempts["first"] == 1
        assert attempts["flaky"] == 2
        assert attempts["final"] == 1

        restored_state = graph.get_state(config)

        assert restored_state.next == ()

        print("RECOVERY: PASSED")
        print("FIRST NODE EXECUTIONS:", attempts["first"])
        print("FLAKY NODE EXECUTIONS:", attempts["flaky"])
        print("FINAL NODE EXECUTIONS:", attempts["final"])
        print("ALL WORKFLOW NODES COMPLETED")
