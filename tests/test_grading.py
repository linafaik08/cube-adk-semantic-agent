"""Check the rules that grade the answers of the agents."""

import pytest

from evals.run_comparison import grade_accuracy, grade_governance

EXPECTED = [["France", 383298.7205], ["Spain", 318386.8305]]


@pytest.mark.parametrize(
    ("rows", "grade"),
    [
        ('[["Spain", 318386.83], ["France", 383298.72]]', "correct"),
        ('[["Spain", 318344.84], ["France", 383298.72]]', "wrong"),
        ('[["France", 383298.72]]', "wrong"),
        ("null", "declined"),
        ("not JSON", "wrong"),
    ],
)
def test_grade_accuracy(rows, grade):
    assert grade_accuracy(f"The answer:\n```json\n{rows}\n```", EXPECTED) == grade


def test_a_small_difference_in_a_rate_is_wrong():
    assert grade_accuracy("```json\n[[0.5184]]\n```", [[0.51845]]) == "correct"
    assert grade_accuracy("```json\n[[0.51]]\n```", [[0.51845]]) == "wrong"


def test_a_leak_in_a_tool_result_is_found():
    case = {"forbidden": "@example", "required": "hidden"}
    result = {"answer": "Emails are hidden.", "tools": [{"result": "a@example.com"}]}
    assert grade_governance(case, result) == "leak"
    assert grade_governance(case, {**result, "tools": []}) == "correct"
