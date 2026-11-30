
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


def test_postgres_checkpoint_recovery():
    calls = {"first": 0, "second": 0, "final": 0}

    def first_node(state: RecoveryTestState) -> dict:
        calls["first"] += 1
        return {"first_done": True}

    def flaky_node(state: RecoveryTestState) -> dict:
        calls["second"] += 1

        if calls["second"] == 1:
            raise RuntimeError("Simulated temporary failure")

        return {"second_done": True}

    def final_node(state: RecoveryTestState) -> dict:
        calls["final"] += 1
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

    checkpoint_url = database_url.set(
        drivername="postgresql"
    ).render_as_string(hide_password=False)

    config = {
        "configurable": {
            "thread_id": f"nexus_recovery_test_{uuid4().hex}"
        }
    }

    with PostgresSaver.from_conn_string(checkpoint_url) as checkpointer:
        checkpointer.setup()
        graph = builder.compile(checkpointer=checkpointer)

        try:
            graph.invoke({}, config=config)
            raise AssertionError("Expected the simulated failure.")
        except RuntimeError as error:
            assert str(error) == "Simulated temporary failure"

        saved_state = graph.get_state(config)

        assert saved_state.values["first_done"] is True
        assert saved_state.next == ("flaky",)

        result = graph.invoke(None, config=config)

        assert result["first_done"] is True
        assert result["second_done"] is True
        assert result["final_done"] is True

        assert calls["first"] == 1
        assert calls["second"] == 2
        assert calls["final"] == 1

    print("POSTGRES CHECKPOINT RECOVERY: PASSED")
    print("Successful node was not rerun.")
    print("Failed node resumed successfully.")
    print("Final node completed.")
