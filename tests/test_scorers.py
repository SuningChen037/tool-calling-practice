from evals.scorers import (
    score_tool_arguments,
    score_answer_facts,
    score_grounding
)
from unittest.mock import Mock


def test_argument_normalization():
    expected = {
        "required_tools": [
            {
                "name": "get_drug_interactions_result",
                "arguments": {
                    "drug_name": "metformin",
                    "interactions": "alcohol"
                }
            }
        ]
    }

    trajectory = [
        {
            "type": "tool_call",
            "tool_name": "get_drug_interactions_result",
            "tool_input": {
                "drug_name": " Metformin ",
                "interactions": "ALCOHOL"
            }
        }
    ]

    score = score_tool_arguments(expected, trajectory)

    assert score["passed"] is True


def test_wrong_argument_fails():
    expected = {
        "required_tools": [
            {
                "name": "get_drug_interactions_result",
                "arguments": {
                    "drug_name": "metformin",
                    "interactions": "alcohol"
                }
            }
        ]
    }

    trajectory = [
        {
            "type": "tool_call",
            "tool_name": "get_drug_interactions_result",
            "tool_input": {
                "drug_name": "metformin",
                "interactions": "ibuprofen"
            }
        }
    ]

    score = score_tool_arguments(expected, trajectory)

    assert score["passed"] is False


def test_no_required_calls_is_not_applicable():
    expected = {
        "required_tool_calls": []
    }

    score = score_tool_arguments(expected, [])

    assert score["passed"] is None
    assert score["applicable"] is False

def test_all_facts_present():
    expected = {
        "answer_facts": ["nausea", "diarrhea"]
    }

    answer = "Metformin may cause nausea and diarrhea."

    result = score_answer_facts(expected, answer)

    assert result["passed"] is True
    assert result["coverage"] == 1.0


def test_missing_fact():
    expected = {
        "answer_facts": ["nausea", "diarrhea"]
    }

    answer = "Metformin may cause nausea."

    result = score_answer_facts(expected, answer)

    assert result["passed"] is False
    assert result["coverage"] == 0.5
    assert "diarrhea" in result["missing_facts"]

def test_grounding_score_two_passes():
    client = Mock()

    client.messages.create.return_value.content = [
        Mock(text='''
        {
            "score": 2,
            "reason": "All claims are supported.",
            "claims": [
                {
                    "text": "Metformin may cause nausea.",
                    "verdict": "supported"
                }
            ]
        }
        ''')
    ]

    result = score_grounding(
        question="What are the side effects of metformin?",
        agent_answer="Metformin may cause nausea.",
        tool_results=[{"side_effects": ["nausea"]}],
        client=client,
    )

    assert result["score"] == 2
    assert result["passed"] is True