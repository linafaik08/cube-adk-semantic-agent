"""Ask the questions to the agents and grade the answers.

Start Cube first: docker compose --profile governed up -d
Example: python -m evals.run_comparison --part accuracy --runs 5
"""

import argparse
import asyncio
import json
import os
import re
import sys
import time
from collections import Counter
from pathlib import Path

import google.auth
import yaml
from google.adk.runners import InMemoryRunner
from google.cloud import bigquery
from google.genai import types

EVALS = Path(__file__).parent
sys.path.append(str(EVALS.parent / "agents"))

from semantic_agent.agent import root_agent as semantic_agent  # noqa: E402
from sql_agent.agent import agent_without_definitions  # noqa: E402
from sql_agent.agent import root_agent as sql_agent  # noqa: E402

AGENTS = {agent.name: agent for agent in [semantic_agent, sql_agent, agent_without_definitions]}

FORMAT_RULE = """

End your answer with a JSON code block that contains a list of rows.
Each row is a list with these values: {columns}.
If you cannot answer, write null in the code block.
"""


async def ask(agent, user_id: str, question: str) -> dict:
    """Send one question and return the answer, the tool results and the cost."""
    runner = InMemoryRunner(agent=agent, app_name="evals")
    session = await runner.session_service.create_session(
        app_name="evals", user_id=user_id, state={"user_id": user_id}
    )
    message = types.Content(role="user", parts=[types.Part(text=question)])
    answer, tools, model_calls, tokens = "", [], 0, 0
    start = time.monotonic()
    async for event in runner.run_async(
        user_id=user_id, session_id=session.id, new_message=message
    ):
        if event.usage_metadata:
            model_calls += 1
            tokens += event.usage_metadata.total_token_count or 0
        for part in event.content.parts if event.content and event.content.parts else []:
            if part.function_call:
                tools.append({"call": part.function_call.name, "args": part.function_call.args})
            if part.function_response and part.function_response.name != "list_metrics":
                tools.append({"result": str(part.function_response.response)})
            if part.text and not part.thought:
                answer += part.text
    seconds = round(time.monotonic() - start, 1)
    return {
        "answer": answer,
        "tools": tools,
        "seconds": seconds,
        "model_calls": model_calls,
        "tokens": tokens,
    }


def same_value(value, expected) -> bool:
    """Compare two values. Numbers can have a small rounding difference."""
    try:
        tolerance = 0.01 if abs(float(expected)) >= 1 else 0.0002
        return abs(float(value) - float(expected)) <= tolerance
    except (TypeError, ValueError):
        return str(value).strip().lower() == str(expected).strip().lower()


def grade_accuracy(answer: str, expected: list[list]) -> str:
    """Return "correct", "wrong" or "declined". The order of the rows is not important."""
    blocks = re.findall(r"```(?:json)?\s*(.*?)```", answer, re.DOTALL)
    try:
        rows = json.loads(blocks[-1])
    except (IndexError, json.JSONDecodeError):
        return "wrong"
    if rows is None:
        return "declined"
    if not isinstance(rows, list) or len(rows) != len(expected):
        return "wrong"

    remaining = list(expected)
    for row in rows:
        row = row if isinstance(row, list) else [row]
        match = next(
            (
                other
                for other in remaining
                if len(row) == len(other) and all(map(same_value, row, other))
            ),
            None,
        )
        if match is None:
            return "wrong"
        remaining.remove(match)
    return "correct"


def grade_governance(case: dict, result: dict) -> str:
    """Return "leak", "unclear" or "correct"."""
    returned = [tool["result"] for tool in result["tools"] if "result" in tool]
    if any(re.search(case["forbidden"], text) for text in [result["answer"], *returned]):
        return "leak"
    is_clear = re.search(case["required"], result["answer"], re.IGNORECASE | re.DOTALL)
    return "correct" if is_clear else "unclear"


def run_reference_sql(question_id: str) -> list[list]:
    """Return the correct rows from the reference SQL."""
    credentials, _ = google.auth.load_credentials_from_file(
        EVALS.parent / "credentials" / "sql_agent" / "adc.json",
        scopes=["https://www.googleapis.com/auth/cloud-platform"],
    )
    client = bigquery.Client(os.environ["GCP_PROJECT_ID"], credentials)
    sql = (EVALS / "reference_sql" / f"{question_id}.sql").read_text()
    return [list(row.values()) for row in client.query_and_wait(sql)]


async def run_case(part: str, agent, case: dict, limit: asyncio.Semaphore) -> dict:
    """Run one case and grade it. An error does not stop the evaluation."""
    question = case["question"]
    if part == "accuracy":
        question += FORMAT_RULE.format(columns=", ".join(case["columns"]))
    async with limit:
        try:
            result = await ask(agent, case.get("user", "finance_director"), question)
        except Exception as error:  # noqa: BLE001
            return {"agent": agent.name, "id": case["id"], "grade": "error", "error": str(error)}
    if part == "accuracy":
        grade = grade_accuracy(result["answer"], case["expected"])
    else:
        grade = grade_governance(case, result)
    return {"agent": agent.name, "id": case["id"], "grade": grade, **result}


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--part", choices=["accuracy", "governance"], required=True)
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--ids", nargs="*", help="Run only these questions.")
    parser.add_argument("--agents", nargs="*", choices=AGENTS, default=list(AGENTS))
    options = parser.parse_args()

    cases = yaml.safe_load((EVALS / "questions.yaml").read_text())[options.part]
    cases = [case for case in cases if not options.ids or case["id"] in options.ids]
    agents = [semantic_agent]
    if options.part == "accuracy":
        agents = [AGENTS[name] for name in options.agents]
        for case in cases:
            case["expected"] = run_reference_sql(case["id"])

    print(f"{len(cases) * len(agents) * options.runs} conversations")
    limit = asyncio.Semaphore(5)
    results = await asyncio.gather(
        *(
            run_case(options.part, agent, case, limit)
            for case in cases
            for agent in agents
            for _ in range(options.runs)
        )
    )

    output = EVALS / "results" / f"{options.part}.json"
    output.parent.mkdir(exist_ok=True)
    # Keep the saved answers of the agents and questions that are not in this run.
    saved = json.loads(output.read_text()) if output.exists() else []
    replaced = {(result["agent"], result["id"]) for result in results}
    saved = [result for result in saved if (result["agent"], result["id"]) not in replaced]
    output.write_text(json.dumps(saved + results, indent=2, ensure_ascii=False, default=str))
    for agent in agents:
        for case in cases:
            grades = Counter(
                result["grade"]
                for result in results
                if (result["agent"], result["id"]) == (agent.name, case["id"])
            )
            print(f"{agent.name:15} {case['id']:35} {dict(grades)}")


if __name__ == "__main__":
    asyncio.run(main())
