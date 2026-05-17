"""LangGraph StateGraph definition for the BI Migration Platform.

Implements the 9-agent pipeline with conditional edges, retry loops,
HIL interrupt nodes, and PostgreSQL checkpointing.
"""
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver

from app.agents.state import MigrationState
from app.agents.assessment_agent import assessment_agent
from app.agents.hil_agent import hil_agent
from app.agents.planner_agent import planner_agent
from app.agents.classification_agent import classification_agent
from app.agents.execution.metadata_extraction import metadata_extraction_node
from app.agents.execution.model_creation import model_creation_node
from app.agents.execution.report_creation import report_creation_node
from app.agents.verification_agent import verification_agent, verification_router
from app.agents.execution.report_creation import report_creation_node
from app.agents.remediation_agent import remediation_agent
from app.agents.publish_agent import publish_agent
from app.agents.summary_agent import summary_agent
from app.config import settings


def _hil_router(state: MigrationState) -> str:
    """Route after HIL: if a pending review exists, interrupt; else continue."""
    pending = [h for h in state.get("hil_queue", []) if h["status"] == "pending"]
    if pending:
        return "hil_checkpoint"
    return "publisher"


def build_graph(checkpointer=None) -> StateGraph:
    builder = StateGraph(MigrationState)

    # Register nodes
    builder.add_node("assessment", assessment_agent)
    builder.add_node("hil_checkpoint", hil_agent)
    builder.add_node("planner", planner_agent)
    builder.add_node("classifier", classification_agent)
    builder.add_node("metadata_extraction", metadata_extraction_node)
    builder.add_node("model_creation", model_creation_node)
    builder.add_node("report_creation", report_creation_node)
    builder.add_node("verifier", verification_agent)
    builder.add_node("remediator", remediation_agent)
    builder.add_node("publisher", publish_agent)
    builder.add_node("summary_generator", summary_agent)

    # Entry point
    builder.set_entry_point("assessment")

    # Linear edges
    builder.add_edge("assessment", "planner")
    builder.add_edge("planner", "classifier")
    builder.add_edge("classifier", "metadata_extraction")
    builder.add_edge("metadata_extraction", "model_creation")
    builder.add_edge("model_creation", "report_creation")
    builder.add_edge("report_creation", "verifier")

    # Conditional: verifier routes to remediator, publisher, or hil_checkpoint
    builder.add_conditional_edges(
        "verifier",
        verification_router,
        {
            "publisher": "publisher",
            "remediator": "remediator",
            "hil_checkpoint": "hil_checkpoint",
        },
    )

    # Remediation loops back to verifier
    builder.add_edge("remediator", "verifier")

    # HIL resumes to publisher after human decision
    builder.add_edge("hil_checkpoint", "publisher")

    # Publisher → summary
    builder.add_edge("publisher", "summary_generator")
    builder.add_edge("summary_generator", END)

    return builder.compile(
        checkpointer=checkpointer,
        interrupt_before=["hil_checkpoint"],
    )


async def create_graph_with_checkpointer(db_connection_string: str) -> StateGraph:
    checkpointer = AsyncPostgresSaver.from_conn_string(db_connection_string)
    await checkpointer.setup()
    return build_graph(checkpointer=checkpointer)
