"""Agent that answers business questions with the semantic layer."""

import os

from google.adk.agents import LlmAgent
from google.adk.tools.tool_context import ToolContext

from shared.cube_client import call_cube, create_token

INSTRUCTION = """
You answer questions about the sales of an online store.

1. Call list_metrics to find the available measures and dimensions.
2. Call query_metrics with their exact names.
3. Give the result, the definition of the measure and the filters.

If the semantic layer does not contain the data, say so. Do not guess.
If Cube denies access, tell the user which data you cannot show.
"""


def list_metrics(tool_context: ToolContext) -> dict:
    """List the measures and dimensions that the user can query."""
    token = create_token(tool_context.state["user_id"])
    return call_cube("meta", token)


def query_metrics(
    measures: list[str], dimensions: list[str], tool_context: ToolContext
) -> dict:
    """Get data from the semantic layer.

    Args:
        measures: Full names of the measures, for example "sales.revenue".
        dimensions: Full names of the dimensions, for example "sales.country".
    """
    # The identity comes from the session. The model cannot change it.
    token = create_token(tool_context.state["user_id"])
    result = call_cube("load", token, {"measures": measures, "dimensions": dimensions})
    return {"error": result["error"]} if "error" in result else {"rows": result["data"]}


root_agent = LlmAgent(
    name="semantic_agent",
    model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
    instruction=INSTRUCTION,
    tools=[list_metrics, query_metrics],
)
