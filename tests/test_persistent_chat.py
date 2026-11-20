from storage.sqlite_store import SQLiteStore
from persistent_chat import PersistentChatService


def test_persistent_chat_across_instances(tmp_path):
    db_path = str(tmp_path / "agent.db")

    received_histories = []

    def fake_agent(history, message):
        received_histories.append(history)
        return f"Reply to: {message}"

    store_1 = SQLiteStore(db_path)
    service_1 = PersistentChatService(
        store=store_1,
        agent=fake_agent
    )

    service_1.chat(
        "session_1",
        "What is metformin?",
        "request_1"
    )

    store_2 = SQLiteStore(db_path)
    service_2 = PersistentChatService(
        store=store_2,
        agent=fake_agent
    )

    service_2.chat(
        "session_1",
        "Does it interact with ibuprofen?",
        "request_2"
    )

    assert received_histories[0] == []

    assert received_histories[1] == [
        {
            "role": "user",
            "content": "What is metformin?"
        },
        {
            "role": "assistant",
            "content": "Reply to: What is metformin?"
        }
    ]
