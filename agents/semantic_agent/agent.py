"""Agent that answers business questions with the semantic layer."""

import os
from datetime import date

from google.adk.agents import LlmAgent
from google.adk.tools.tool_context import ToolContext

from shared.cube_client import call_cube, create_token, describe_access

INSTRUCTION = f"""
You answer questions about the sales of an online store.
Today is {date.today()}.

1. Call list_metrics to find the available measures and dimensions.
2. Call query_metrics with their exact names.
3. Give the result, the definition of the measure and the filters.
4. Read the access note. Tell the user about each limit that changes this answer.
   A limit on countries changes all totals. Do not write about the other limits.

If the semantic layer does not contain the data, say so. Do not guess.
If Cube denies access, tell the user which data you cannot show.
"""


def list_metrics(tool_context: ToolContext) -> dict:
    """List the measures and dimensions that the user can query."""
    user_id = tool_context.state.get("user_id", "no_group")
    result = call_cube("meta", create_token(user_id))
    return {**result, "access": describe_access(user_id)}


def query_metrics(
    measures: list[str],
    dimensions: list[str],
    tool_context: ToolContext,
    filters: list[dict] | None = None,
    limit: int = 100,
) -> dict:
    """Get data from the semantic layer.

    Args:
        measures: Full names of the measures, for example "sales.revenue".
        dimensions: Full names of the dimensions, for example "sales.country".
            For dates, add a period, for example "sales.created_at.month".
        filters: Conditions on dimensions. Each condition has three keys:
            {"member": "sales.country", "operator": "equals", "values": ["Japan"]}
            For dates, use the operator "inDateRange" with two dates:
            {"member": "sales.created_at", "operator": "inDateRange",
            "values": ["2024-01-01", "2024-12-31"]}
        limit: Maximum number of rows. If you get this number, more rows can exist.
    """
    # The identity comes from the session. The model cannot change it.
    user_id = tool_context.state.get("user_id", "no_group")
    query = {
        "measures": measures,
        "dimensions": dimensions,
        "filters": filters or [],
        "limit": limit,
    }
    result = call_cube("load", create_token(user_id), query)

    access = describe_access(user_id)
    if "error" in result:
        return {"error": result["error"], "access": access}
    return {"rows": result["data"], "access": access}


root_agent = LlmAgent(
    name="semantic_agent",
    model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
    instruction=INSTRUCTION,
    tools=[list_metrics, query_metrics],
)
