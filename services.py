from main import chat


def execute_chat(session_id: str, message: str, chat_fn=None) -> dict:
    if chat_fn is None:
        chat_fn = chat
    
    result = chat_fn(session_id, message)

    if result["status"] != "completed":
        raise AgentExecutionError(result["status"])

    return result


class AgentExecutionError(Exception):
    def __init__(self, status: str):
        self.status = status
        super().__init__(status)