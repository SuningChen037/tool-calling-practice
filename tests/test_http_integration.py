from fastapi.testclient import TestClient

from api import app, get_chat_service
from services import AgentExecutionError


def test_http_success():
    def fake_chat_service(session_id, message):
        return {
            "session_id": session_id,
            "answer": "Metformin may cause nausea.",
            "status": "completed"
        }

    app.dependency_overrides[get_chat_service] = (
        lambda: fake_chat_service
    )

    try:
        client = TestClient(app)

        response = client.post(
            "/chat",
            json={
                "session_id": "session_001",
                "message": "What are the side effects of metformin?"
            }
        )

        assert response.status_code == 200
        assert response.json()["answer"] == (
            "Metformin may cause nausea."
        )
        assert response.json()["status"] == "completed"

    finally:
        app.dependency_overrides.clear()


def test_http_agent_failure():
    def fake_chat_service(session_id, message):
        raise AgentExecutionError("max_steps_exceeded")

    app.dependency_overrides[get_chat_service] = (
        lambda: fake_chat_service
    )

    try:
        client = TestClient(app)

        response = client.post(
            "/chat",
            json={
                "session_id": "session_002",
                "message": "Check drug interactions"
            }
        )

        assert response.status_code == 500
        assert response.json()["detail"]["status"] == (
            "max_steps_exceeded"
        )

    finally:
        app.dependency_overrides.clear()
