from pydantic import BaseModel, Field
from typing import Literal

class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1)
    message: str = Field(min_length=1)

class ChatResponse(BaseModel):
    session_id: str
    answer: str | None
    status: Literal[
        "completed",
        "empty_response",
        "max_steps_exceeded"
    ]