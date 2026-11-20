from types import SimpleNamespace
import pytest
from unittest.mock import Mock

from evals.judge import (
    judge_grounding,
    JudgeOutputError,
    GROUNDING_JUDGE_SYSTEM_PROMPT,
    JudgeAPIError
)


class FakeMessages:
    def __init__(self, response_text):
        self.response_text = response_text
        self.last_call = None

    def create(self, **kwargs):
        self.last_call = kwargs
        return SimpleNamespace(
            content=[
                SimpleNamespace(
                    type="text",
                    text=self.response_text
                )
            ]
        )

class FakeClient:
    def __init__(self, response_text):
        # TODO:
        # Create a FakeMessages instance
        # and assign it to self.messages
        self.messages = FakeMessages(response_text)

def test_invalid_json_raises_judge_output_error():
    fake_client = FakeClient(
        response_text='{"score": 2, "reason":'
    )

    with pytest.raises(JudgeOutputError):
        judge_grounding(
            question="What are the side effects of metformin?",
            agent_answer="Metformin may cause nausea.",
            tool_results=[
                {"side_effects": ["nausea", "diarrhea"]}
            ],
            client=fake_client,
        )

def test_judge_grounding_extracts_response_text():
    expected_text = """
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
    """

    fake_client = FakeClient(
        response_text=expected_text
    )

    result = judge_grounding(
        question="What are the side effects of metformin?",
        agent_answer="Metformin may cause nausea.",
        tool_results=[
            {"side_effects": ["nausea", "diarrhea"]}
        ],
        client=fake_client,
    )
    
    call = fake_client.messages.last_call
    assert call is not None
    assert call["system"] == GROUNDING_JUDGE_SYSTEM_PROMPT
    assert call["messages"][0]["role"] == "user"

    user_prompt = call["messages"][0]["content"]

    assert "What are the side effects of metformin?" in user_prompt
    assert "Metformin may cause nausea." in user_prompt

    assert "side_effects" in user_prompt
    assert "diarrhea" in user_prompt
    assert "nausea." in user_prompt

def test_invalid_schema_raises_judge_output_error():
    fake_client = FakeClient(
        response_text='{"score": 5, "reason": "Invalid", "claims": []}'
    )

    with pytest.raises(JudgeOutputError):
        judge_grounding(
            question="What are the side effects of metformin?",
            agent_answer="Metformin may cause nausea.",
            tool_results=[{"side_effects": ["nausea"]}],
            client=fake_client,
        )

def test_api_failure_raises_judge_api_error():
    client = Mock()
    client.messages.create.side_effect = RuntimeError(
        "Simulated API failure"
    )

    with pytest.raises(JudgeAPIError):
        judge_grounding(
            question="What are the side effects of metformin?",
            agent_answer="Metformin may cause nausea.",
            tool_results=[{"side_effects": ["nausea"]}],
            client=client,
        )
