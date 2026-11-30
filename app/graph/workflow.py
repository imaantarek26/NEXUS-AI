
from langgraph.graph import StateGraph, START, END
from langgraph.types import RetryPolicy
from langgraph.checkpoint.memory import MemorySaver

from app.graph.state import NexusState

from app.agents.orchestrator import orchestrator_agent
from app.agents.research import research_agent
from app.agents.analyst import analyst_agent
from app.agents.strategy import strategy_agent
from app.agents.verification import verification_agent
from app.agents.approval import approval_agent
from app.agents.reporting import reporting_agent


def route_after_verification(state: NexusState) -> str:
    """Continue only when verification passes."""

    verification = state.get("verification_result", {})

    if verification.get("status") == "passed":
        return "approval"

    return "failed"


def route_after_approval(state: NexusState) -> str:
    """Continue to reporting only after human approval."""

    if state.get("approval_status") == "approved":
        return "reporting"

    return "rejected"


# --------------------------------------------------
# RETRY POLICIES
# --------------------------------------------------

AGENT_RETRY_POLICY = RetryPolicy(
    max_attempts=3,
    initial_interval=1.0,
    backoff_factor=2.0,
    max_interval=5.0,
    jitter=True,
    retry_on=(TimeoutError, ConnectionError, RuntimeError)
)

FINAL_RETRY_POLICY = RetryPolicy(
    max_attempts=2,
    initial_interval=1.0,
    backoff_factor=2.0,
    max_interval=5.0,
    jitter=True,
    retry_on=(TimeoutError, ConnectionError, RuntimeError)
)


# --------------------------------------------------
# BUILD GRAPH
# --------------------------------------------------

builder = StateGraph(NexusState)


# Register agents
builder.add_node("orchestrator", orchestrator_agent)

builder.add_node(
    "research",
    research_agent,
    retry_policy=AGENT_RETRY_POLICY
)

builder.add_node(
    "analyst",
    analyst_agent,
    retry_policy=AGENT_RETRY_POLICY
)

builder.add_node(
    "strategy",
    strategy_agent,
    retry_policy=AGENT_RETRY_POLICY
)

builder.add_node(
    "verification",
    verification_agent,
    retry_policy=FINAL_RETRY_POLICY
)

builder.add_node("approval", approval_agent)

builder.add_node(
    "reporting",
    reporting_agent,
    retry_policy=FINAL_RETRY_POLICY
)


# Entry point
builder.add_edge(START, "orchestrator")


# Parallel execution
builder.add_edge("orchestrator", "research")
builder.add_edge("orchestrator", "analyst")


# Strategy waits for both agents
builder.add_edge("research", "strategy")
builder.add_edge("analyst", "strategy")


# Verification
builder.add_edge("strategy", "verification")


# Human approval routing
builder.add_conditional_edges(
    "verification",
    route_after_verification,
    {
        "approval": "approval",
        "failed": END
    }
)


# Approval routing
builder.add_conditional_edges(
    "approval",
    route_after_approval,
    {
        "reporting": "reporting",
        "rejected": END
    }
)


# Reporting
builder.add_edge("reporting", END)


# --------------------------------------------------
# GRAPH FACTORY
# --------------------------------------------------

def build_graph(checkpointer):
    """Compile the NEXUS graph with the supplied checkpointer."""

    return builder.compile(checkpointer=checkpointer)


# Temporary fallback for imports and isolated tests.
# FastAPI startup replaces this with the PostgreSQL-backed graph.
nexus_graph = build_graph(MemorySaver())
