import pytest
from pydantic import ValidationError
from models import ChatRequest, ChatResponse


def test_valid_chat_request():
    request = ChatRequest(
        session_id="session_A",
        message="Tell me about metformin."
    )

    assert request.session_id == "session_A"
    assert request.message == "Tell me about metformin."


def test_empty_message():
    with pytest.raises(ValidationError):
        ChatRequest(
            session_id="session_A",
            message=""
        )


def test_invalid_message_type():
    with pytest.raises(ValidationError):
        ChatRequest(
            session_id="session_A",
            message=["metformin"]
        )


def test_valid_chat_response():
    response = ChatResponse(
        session_id="session_A",
        answer="Metformin has several side effects.",
        status="completed"
    )

    assert response.status == "completed"
    assert response.answer is not None


def test_failed_chat_response():
    response = ChatResponse(
        session_id="session_A",
        answer=None,
        status="max_steps_exceeded"
    )

    assert response.answer is None


def test_invalid_response_status():
    with pytest.raises(ValidationError):
        ChatResponse(
            session_id="session_A",
            answer="Hello",
            status="unknown"
        )