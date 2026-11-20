import pytest
from fastapi.testclient import TestClient
from anthropic import APITimeoutError
from services import execute_chat
from functools import partial
import httpx
from concurrency import AgentBusyError
import api

client = TestClient(api.app)

@pytest.fixture(autouse=True)
def reset_dependency_overrides():
    yield
    api.app.dependency_overrides.clear()

def override_chat(fake_chat):
    api.app.dependency_overrides[
        api.get_chat_service
    ] = lambda: partial(
        execute_chat,
        chat_fn=fake_chat
    )
def test_chat_success():
    def fake_chat(session_id, message):
        assert session_id == "session_A"
        assert message == "Tell me about metformin."

        return {
            "answer": "Metformin may cause nausea.",
            "status": "completed",
            "trajectory": []
        }

    override_chat(fake_chat)

    response = client.post(
        "/chat",
        json={
            "session_id": "session_A",
            "message": "Tell me about metformin."
        }
    )

    assert response.status_code == 200
    assert response.json() == {
        "session_id": "session_A",
        "answer": "Metformin may cause nausea.",
        "status": "completed"
    }

def test_chat_invalid_request():
    def fake_chat(session_id, message):
        pytest.fail("chat() should not be called")

    override_chat(fake_chat)
    response = client.post(
        "/chat",
        json={
            "session_id": "session_A",
            "message": []
        }
    )

    assert response.status_code == 422

def test_chat_agent_failure():
    def fake_chat(session_id, message):
        return {
            "answer": None,
            "status": "max_steps_exceeded",
            "trajectory": []
        }

    override_chat(fake_chat)
    response = client.post(
        "/chat",
        json={
            "session_id": "session_A",
            "message": "Tell me about metformin."
        }
    )

    assert response.status_code == 500
    assert response.json()["detail"]["status"] == "max_steps_exceeded"

def test_chat_empty_response():
    def fake_chat(session_id, message):
        return {
            "answer": None,
            "status": "empty_response",
            "trajectory": []
        }

    override_chat(fake_chat)

    response = client.post(
        "/chat",
        json={
            "session_id": "session_A",
            "message": "Tell me about metformin."
        }
    )

    assert response.status_code == 502
    assert response.json()["detail"]["status"] == "empty_response"

def test_chat_timeout():
    # TODO 1:
    # 创建 fake_chat()，模拟 Anthropic API Timeout
    def fake_chat(session_id, message):
        raise APITimeoutError(
            request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
        )


    # TODO 2:
    # monkeypatch api.chat
    override_chat(fake_chat)

    # TODO 3:
    # 使用 TestClient POST /chat
    response = client.post(
        "/chat",
        json={
            "session_id": "session_A",
            "message": "Tell me about metformin."
        }
    )   

    # TODO 4:
    # Assert HTTP 504
    assert response.status_code == 504

def test_chat_async_success():
    def fake_chat(session_id, message):
        return {
            "status": "completed",
            "answer": "Metformin information",
            "trajectory": []
        }

    override_chat(fake_chat)

    response = client.post(
        "/chat-async",
        json={
            "session_id": "session_A",
            "message": "What is metformin?"
        }
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "Metformin information"


def test_chat_async_busy(monkeypatch):
    async def fake_execute(chat_service, session_id, message):
        raise AgentBusyError("Agent capacity unavailable")

    monkeypatch.setattr(
        api.agent_limiter,
        "execute",
        fake_execute
    )

    response = client.post(
        "/chat-async",
        json={
            "session_id": "session_A",
            "message": "What is metformin?"
        }
    )

    assert response.status_code == 503
    assert response.json()["detail"]["status"] == "agent_busy"