from uuid import uuid4
import os

from fastapi import FastAPI, HTTPException, Depends
from services import execute_chat, AgentExecutionError
from models import ChatRequest, ChatResponse
from starlette.concurrency import run_in_threadpool
from agent_adapter import drug_agent_adapter
from storage.sqlite_store import SQLiteStore
from persistent_chat import PersistentChatService

from anthropic import (
    APITimeoutError,
    APIConnectionError,
    RateLimitError,
)

from concurrency import (
    AgentBusyError,
    AgentConcurrencyLimiter
)

agent_limiter = AgentConcurrencyLimiter(
    max_concurrent = 3,
    acquire_timeout = 2.0
)

app = FastAPI(title="Drug Agent API")
store = SQLiteStore(os.getenv("DB_PATH", "agent.db"))
persistent_service = PersistentChatService(
    store = store,
    agent = drug_agent_adapter
)

def persistent_service_chat(session_id, message):
    answer = persistent_service.chat(
        session_id=session_id,
        message = message,
        request_id = str(uuid4())
    )

    return {
        "session_id": session_id,
        "answer": answer,
        "status": "completed"
    }

def get_chat_service():
    return persistent_service_chat

ERROR_STATUS_CODES = {
    "max_steps_exceeded": 500,
    "empty_response": 502,
    "service_unavailable": 503,
}

@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(
    request: ChatRequest,
    chat_service = Depends(get_chat_service)
):
    try:
        result = chat_service(request.session_id, request.message)

    except APITimeoutError:
        raise HTTPException(
            status_code=504,
            detail={
                "status": "upstream_timeout",
                "message": "Claude API timed out."
            }
        )

    except RateLimitError:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "rate_limited",
                "message": "Claude API rate limit exceeded."
            }
        )

    except APIConnectionError:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "service_unavailable",
                "message": "Could not connect to Claude API."
            }
        )

    except AgentExecutionError as exc:
        raise HTTPException(
            status_code=ERROR_STATUS_CODES.get(
                exc.status, 500
            ),
            detail={
                "status": exc.status,
                "message": "Agent could not complete the request."
            }
        )

    if result["status"] != "completed":
        status = result["status"]

        raise HTTPException(
            status_code=ERROR_STATUS_CODES.get(status, 500),
            detail={
                "status": status,
                "message": "Agent could not complete the request."
            }
        )

    return ChatResponse(
        session_id=request.session_id,
        answer=result["answer"],
        status=result["status"]
    )

@app.post("/chat-async", response_model=ChatResponse)
async def chat_async_endpoint(
    request: ChatRequest,
    chat_service=Depends(get_chat_service)
):
    try:
        result = await agent_limiter.execute(
            chat_service,
            request.session_id,
            request.message
        )

    except AgentBusyError:
        raise HTTPException(
            status_code=503,
            detail={
                "status": "agent_busy",
                "message": "Agent is temporarily at capacity."
            }
        )

    except AgentExecutionError as exc:
        raise HTTPException(
            status_code=ERROR_STATUS_CODES.get(exc.status, 500),
            detail={
                "status": exc.status,
                "message": "Agent could not complete the request."
            }
        )

    except APITimeoutError:
        raise HTTPException(
            status_code=504,
            detail={
                "status": "upstream_timeout",
                "message": "Claude API timed out."
            }
        )

    except (RateLimitError, APIConnectionError):
        raise HTTPException(
            status_code=503,
            detail={
                "status": "upstream_unavailable",
                "message": "Claude API is temporarily unavailable."
            }
        )

    return ChatResponse(
        session_id=request.session_id,
        answer=result["answer"],
        status=result["status"]
    )

@app.get("/health")
def health_check():
    return {"status": "ok"}