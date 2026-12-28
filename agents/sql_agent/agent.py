"""Agent that writes its own SQL. We compare it with the semantic agent."""

import os
from pathlib import Path

import google.auth
import yaml
from dotenv import load_dotenv
from google.adk.agents import LlmAgent
from google.adk.integrations.bigquery import BigQueryCredentialsConfig, BigQueryToolset
from google.adk.integrations.bigquery.config import BigQueryToolConfig, WriteMode

load_dotenv()

ROOT = Path(__file__).parents[2]
PROJECT = os.environ["GCP_PROJECT_ID"]


def read_glossary() -> str:
    """Return the descriptions from the Cube files.

    The two agents then have the same definitions. Only the method is different.
    """
    lines = []
    for path in sorted((ROOT / "cube" / "model").rglob("*.yml")):
        model = yaml.safe_load(path.read_text())
        for item in model.get("cubes", []) + model.get("views", []):
            if "meta" in item:
                lines.append(item["meta"]["ai_context"])
            for member in item.get("measures", []) + item.get("dimensions", []):
                if "description" in member:
                    lines.append(f"- {member['name']}: {member['description']}")
    return "\n".join(lines)


INSTRUCTION = f"""
You answer questions about the sales of an online store.
The data is in the BigQuery dataset `{PROJECT}.thelook_frozen`.

1. Use list_table_ids and get_table_info to read the tables.
2. Write a SQL query and run it with execute_sql.
3. Give the result, the definition of the measure and the filters.

If the tables do not contain the data, say so. Do not guess.
"""

# This service account can only read the thelook_frozen dataset.
credentials, _ = google.auth.load_credentials_from_file(
    ROOT / "credentials" / "sql_agent" / "adc.json",
    scopes=["https://www.googleapis.com/auth/cloud-platform"],
)

bigquery_tools = BigQueryToolset(
    tool_filter=["list_table_ids", "get_table_info", "execute_sql"],
    credentials_config=BigQueryCredentialsConfig(credentials=credentials),
    bigquery_tool_config=BigQueryToolConfig(
        write_mode=WriteMode.BLOCKED,
        compute_project_id=PROJECT,
        default_project_id=PROJECT,
        default_dataset_id="thelook_frozen",
        maximum_bytes_billed=200_000_000,
        max_query_result_rows=100,
    ),
)


def create_agent(name: str, instruction: str) -> LlmAgent:
    """Create an agent that reads the tables and writes SQL."""
    return LlmAgent(
        name=name,
        model=os.getenv("GEMINI_MODEL", "gemini-flash-latest"),
        instruction=instruction,
        tools=[bigquery_tools],
    )


root_agent = create_agent(
    "sql_agent", f"{INSTRUCTION}\nBusiness definitions:\n{read_glossary()}\n"
)

# The evaluation uses this agent to measure the effect of the definitions.
agent_without_definitions = create_agent("sql_agent_no_definitions", INSTRUCTION)
