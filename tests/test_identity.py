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
    assert set(schema["properties"]) == {"measures", "dimensions", "filters", "limit"}


def test_tool_uses_the_user_from_the_session(monkeypatch):
    used = []
    monkeypatch.setattr(agent, "create_token", lambda user_id: used.append(user_id))
    monkeypatch.setattr(agent, "call_cube", lambda *args: {"data": []})
    context = FakeToolContext({"user_id": "france_manager"})
    result = agent.query_metrics(["sales.revenue"], [], context)
    assert used == ["france_manager"]
    assert "limited to France" in result["access"]


def test_session_without_a_user_has_no_access(monkeypatch):
    monkeypatch.setattr(agent, "call_cube", lambda *args: {"data": []})
    result = agent.query_metrics(["sales.revenue"], [], FakeToolContext({}))
    assert "no access" in result["access"]
