import pytest

from services import execute_chat, AgentExecutionError


def test_execute_chat_success():
    def fake_chat(session_id, message):
        assert session_id == "session_A"
        assert message == "What is metformin?"

        return {
            "status": "completed",
            "answer": "Metformin is a medication.",
            "trajectory": []
        }

    result = execute_chat(
        "session_A",
        "What is metformin?",
        chat_fn=fake_chat
    )

    assert result["status"] == "completed"
    assert result["answer"] == "Metformin is a medication."


def test_execute_chat_failure():
    def fake_chat(session_id, message):
        return {
            "status": "max_steps_exceeded",
            "answer": None,
            "trajectory": []
        }

    with pytest.raises(AgentExecutionError) as exc_info:
        execute_chat(
            "session_A",
            "What is metformin?",
            chat_fn=fake_chat
        )

    assert exc_info.value.status == "max_steps_exceeded"
