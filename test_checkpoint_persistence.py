
from typing import TypedDict

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver

from app.database.connection import database_url


class CheckpointTestState(TypedDict):
    value: int


def increment_node(state: CheckpointTestState) -> dict:
    return {"value": state["value"] + 1}


def build_test_graph(checkpointer):
    builder = StateGraph(CheckpointTestState)

    builder.add_node("increment", increment_node)
    builder.add_edge(START, "increment")
    builder.add_edge("increment", END)

    return builder.compile(checkpointer=checkpointer)


def test_postgres_checkpoint_persistence():

    checkpoint_url = database_url.set(
        drivername="postgresql"
    ).render_as_string(hide_password=False)

    config = {
        "configurable": {
            "thread_id": "nexus_checkpoint_test_20261130"
        }
    }

    with PostgresSaver.from_conn_string(checkpoint_url) as checkpointer:

        graph = build_test_graph(checkpointer)

        result = graph.invoke(
            {"value": 41},
            config=config
        )

        assert result["value"] == 42

        saved_state = graph.get_state(config)

        assert saved_state.values["value"] == 42

    with PostgresSaver.from_conn_string(checkpoint_url) as checkpointer:

        graph = build_test_graph(checkpointer)

        restored_state = graph.get_state(config)

        assert restored_state.values["value"] == 42
        assert restored_state.next == ()

    print("POSTGRES CHECKPOINT PERSISTENCE: PASSED")
    print("Initial execution: 41 -> 42")
    print("Checkpoint restored through a new connection.")
