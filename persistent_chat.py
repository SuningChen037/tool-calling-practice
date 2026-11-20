from storage.sqlite_store import SQLiteStore


class PersistentChatService:
    def __init__(self, store, agent):
        self.store = store
        self.agent = agent

    def chat(self, session_id, message, request_id):
        self.store.create_session(session_id)

        claimed = self.store.claim_request(
            request_id, session_id, message
        )
        if not claimed:
            existing = self.store.get_request(request_id)
            if existing["session_id"] != session_id or existing["message"] != message:
                raise ValueError("Request Id reused with different input")
            if existing["status"] == "completed":
                return existing["response"]
            raise RuntimeError("Request already processing")


        history = self.store.get_messages(session_id)

        response = self.agent(
            history=history,
            message=message
        )

        self.store.save_exchange(
            session_id,
            message,
            response,
            request_id
        )

        return response