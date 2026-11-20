import pytest

from storage.sqlite_store import SQLiteStore


@pytest.fixture
def store(tmp_path):
    db_path = tmp_path / "test_agent.db"
    return SQLiteStore(str(db_path))


def test_create_and_get_messages(store):
    store.create_session("session_1")

    store.save_message(
        "session_1",
        "user",
        "What is metformin?"
    )

    store.save_message(
        "session_1",
        "assistant",
        "Metformin is a medication..."
    )

    history = store.get_messages("session_1")

    assert history == [
        {
            "role": "user",
            "content": "What is metformin?"
        },
        {
            "role": "assistant",
            "content": "Metformin is a medication..."
        }
    ]


def test_persistence_across_instances(tmp_path):
    db_path = str(tmp_path / "agent.db")

    store_1 = SQLiteStore(db_path)
    store_1.create_session("session_1")
    store_1.save_message(
        "session_1",
        "user",
        "Hello"
    )

    # Simulate a new application instance
    store_2 = SQLiteStore(db_path)

    history = store_2.get_messages("session_1")

    assert history == [
        {"role": "user", "content": "Hello"}
    ]


def test_foreign_key_constraint(store):
    with pytest.raises(Exception):
        store.save_message(
            "nonexistent_session",
            "user",
            "Hello"
        )