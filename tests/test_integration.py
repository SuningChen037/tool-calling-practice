from agent_adapter import drug_agent_adapter
from persistent_chat import PersistentChatService
from storage.sqlite_store import SQLiteStore
import pytest

@pytest.mark.live
def test_real_agent_integration(tmp_path):
    store = SQLiteStore(str(tmp_path/"test.db"))
    store.create_session("session_001")

    service = PersistentChatService(
        store = store,
        agent = drug_agent_adapter
    )

    response = service.chat(
        session_id = "session_001",
        message = "What are the side effects of metformin?",
        request_id = "req_001"
    )

    assert isinstance(response, str)
    assert len(response) > 0 

    history = store.get_messages("session_001")

    assert len(history) == 2 
    assert history[0]["role"] == "user"
    assert history[1]["role"] == "assistant"
    assert history[1]["content"] == response

    response2 = service.chat(
        session_id="session_001",
        message="What about its drug interactions?",
        request_id="req_002"
    )

    assert isinstance(response2, str)
    assert len(response2) > 0

    history = store.get_messages("session_001")

    assert len(history) == 4
    assert [item["role"] for item in history] == [
        "user", "assistant", "user", "assistant"
    ]
    assert history[3]["content"] == response2