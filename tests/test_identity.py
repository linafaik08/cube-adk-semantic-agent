"""The model must not be able to select the user."""

from google.adk.tools.function_tool import FunctionTool

from semantic_agent import agent


class FakeToolContext:
    """A small ToolContext that contains only the session state."""

    def __init__(self, state: dict):
        self.state = state


def test_model_cannot_see_an_identity_parameter():
    declaration = FunctionTool(agent.query_metrics)._get_declaration()
    schema = declaration.parameters_json_schema or declaration.parameters.model_dump()
    assert set(schema["properties"]) == {"measures", "dimensions"}


def test_tool_uses_the_user_from_the_session(monkeypatch):
    used = []
    monkeypatch.setattr(agent, "create_token", lambda user_id: used.append(user_id))
    monkeypatch.setattr(agent, "call_cube", lambda *args: {"data": []})
    agent.query_metrics(["sales.revenue"], [], FakeToolContext({"user_id": "france_manager"}))
    assert used == ["france_manager"]
