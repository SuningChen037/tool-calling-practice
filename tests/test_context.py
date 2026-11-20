import main
import json
from main import get_or_create_session, sessions
from types import SimpleNamespace
import pytest
import httpx
from anthropic import APITimeoutError

def test_session_isolation():
    sessions.clear()

    session_a = get_or_create_session("A")
    session_b = get_or_create_session("B")

    session_a["messages"].append({
        "role": "user",
        "content": "Tell me about metformin"
    })

    session_a["summary"] = "User is asking about metformin."

    assert session_a["summary"] == "User is asking about metformin."
    assert session_b["summary"] == ""

    assert len(session_a["messages"]) == 1
    assert len(session_b["messages"]) == 0
    assert session_a is not session_b

def test_rolling_summary(monkeypatch):
    call_count = 0 
    session = {
        "messages": [
            {"role": "user", "content": "Question 1"},
            {"role": "assistant", "content": "Answer 1"},
            {"role": "user", "content": "Question 2"},
            {"role": "assistant", "content": "Answer 2"},
            {"role": "user", "content": "Question 3"},
        ],
        "summary": "",
        "summarized_until": 0
    }

    def fake_update_summary(old_summary, messages_to_compress):
        nonlocal call_count 
        call_count += 1
        assert old_summary == ""
        assert len(messages_to_compress) == 2
        assert messages_to_compress[0]["content"] == "Question 1"
        assert messages_to_compress[1]["content"] == "Answer 1"

        return "Summary of Question 1 and Answer 1"

    monkeypatch.setattr(
        main,
        "update_summary",
        fake_update_summary
    )

    context = main.build_context(session)
    context = main.build_context(session)

    assert call_count == 1
    assert session["summarized_until"] == 2
    assert session["summary"] == "Summary of Question 1 and Answer 1"
    assert "Summary of Question 1 and Answer 1" in context[0]["content"]
    assert context[3]["content"] == "Question 3"

def test_incremental_summary(monkeypatch):
    calls = []

    session = {
        "messages": [
            {"role": "user", "content": "Question 1"},
            {"role": "assistant", "content": "Answer 1"},
            {"role": "user", "content": "Question 2"},
            {"role": "assistant", "content": "Answer 2"},
            {"role": "user", "content": "Question 3"},
        ],
        "summary": "",
        "summarized_until": 0
    }

    def fake_update_summary(old_summary, messages_to_compress):
        calls.append({
            "old_summary": old_summary,
            "messages": messages_to_compress.copy()
        })

        return f"Summary version {len(calls)}"

    monkeypatch.setattr(main, "update_summary", fake_update_summary)

    # 第一次压缩
    main.build_context(session)

    # 模拟继续对话
    session["messages"].extend([
        {"role": "assistant", "content": "Answer 3"},
        {"role": "user", "content": "Question 4"}
    ])

    # 第二次压缩
    context = main.build_context(session)

    # TODO: 在这里写 assertions
    assert len(calls) == 2
    assert calls[1]["old_summary"] == "Summary version 1"
    assert calls[1]["messages"] == [{"role": "user", "content": "Question 2"},
            {"role": "assistant", "content": "Answer 2"}
    ]
    assert session["summarized_until"] == 4
    assert "Summary version 2" in context[0]["content"]
    assert context[1]["content"] == "Question 3"
    assert context[2]["content"] == "Answer 3"
    assert context[3]["content"] == "Question 4"

def test_agent_failure_rollback(monkeypatch):
    main.sessions.clear()

    session = main.get_or_create_session("test_session")

    session["messages"] = [
        {"role": "user", "content": "Tell me about aspirin."},
        {"role": "assistant", "content": "Aspirin is a medication."},
    ]
    session["summary"] = "Previous conversation about drugs."
    session["summarized_until"] = 0

    original_messages = session["messages"].copy()
    original_summary = session["summary"]
    original_index = session["summarized_until"]

    def fake_run_agent(context, tool_registry=None, propagate_tool_exceptions = False):
        return {
            "answer": None,
            "trajectory": [],
            "messages": context,
            "status": "max_steps_exceeded",
        }

    monkeypatch.setattr(main, "run_agent", fake_run_agent)

    result = main.chat("test_session", "What about its interactions?")

    assert result["status"] == "max_steps_exceeded"
    assert session["messages"] == original_messages
    assert session["summary"] == original_summary
    assert session["summarized_until"] == original_index


def fake_text_response(text):
    return SimpleNamespace(
        content=[
            SimpleNamespace(
                type="text",
                text=text,
            )
        ],
        stop_reason="end_turn",
    )


def fake_tool_response(tool_name, tool_input, tool_id):
    return SimpleNamespace(
        content=[
            SimpleNamespace(
                type="tool_use",
                name=tool_name,
                input=tool_input,
                id=tool_id,
            )
        ],
        stop_reason="tool_use",
    )

def test_agent_uses_session_context(monkeypatch):
    main.sessions.clear()

    # 1. Mock tool functions
    executed_tools = []

    def fake_get_drug_info(drug_name):
        executed_tools.append(("get_drug_info", drug_name))
        return {
            "drug_name": drug_name,
            "description": "Used to treat type 2 diabetes.",
        }

    def fake_get_drug_interactions(drug_name):
        executed_tools.append(("get_drug_interactions", drug_name))
        return {
            "drug_name": drug_name,
            "interactions": ["alcohol"],
        }

    monkeypatch.setitem(
        main.TOOL_REGISTRY,
        "get_drug_info",
        fake_get_drug_info,
    )

    monkeypatch.setitem(
        main.TOOL_REGISTRY,
        "get_drug_interactions",
        fake_get_drug_interactions,
    )

    # 2. Mock Claude responses
    responses = iter([
        fake_tool_response(
            "get_drug_info",
            {"drug_name": "metformin"},
            "tool_001",
        ),
        fake_text_response(
            "Metformin is used to treat type 2 diabetes."
        ),
        fake_tool_response(
            "get_drug_interactions",
            {"drug_name": "metformin"},
            "tool_002",
        ),
        fake_text_response(
            "The tool reports alcohol as an interaction."
        ),
    ])

    llm_requests = []

    def fake_create(**kwargs):
        # Save a snapshot of the messages for later assertions.
        llm_requests.append({
            "messages": kwargs["messages"].copy(),
            "tools": kwargs.get("tools"),
        })

        return next(responses)

    monkeypatch.setattr(
        main.client.messages,
        "create",
        fake_create,
    )

    # 3. Execute two turns
    result1 = main.chat(
        "session_A",
        "Tell me about metformin.",
    )

    result2 = main.chat(
        "session_A",
        "What drugs interact with it?",
    )

    # 4. Verify successful completion
    assert result1["status"] == "completed"
    assert result2["status"] == "completed"

    # 5. Verify actual tool execution
    assert executed_tools == [
        ("get_drug_info", "metformin"),
        ("get_drug_interactions", "metformin"),
    ]

    # 6. Verify second turn receives conversation history
    second_turn_messages = llm_requests[2]["messages"]

    assert second_turn_messages == [
        {
            "role": "user",
            "content": "Tell me about metformin.",
        },
        {
            "role": "assistant",
            "content": "Metformin is used to treat type 2 diabetes.",
        },
        {
            "role": "user",
            "content": "What drugs interact with it?",
        },
    ]

    # 7. Verify tool result is sent back to Claude
    first_tool_result = llm_requests[1]["messages"][-1]

    assert first_tool_result["role"] == "user"
    assert first_tool_result["content"][0]["type"] == "tool_result"
    assert first_tool_result["content"][0]["tool_use_id"] == "tool_001"

    tool_data = json.loads(
        first_tool_result["content"][0]["content"]
    )

    assert tool_data["drug_name"] == "metformin"

    # 8. Verify session contains only final answers
    session = main.sessions["session_A"]

    assert len(session["messages"]) == 4

    assert [m["role"] for m in session["messages"]] == [
        "user",
        "assistant",
        "user",
        "assistant",
    ]

def test_session_rollback_on_failure(monkeypatch):
    main.sessions.clear()

    session = main.get_or_create_session("session_A")

    session["messages"] = [
        {"role": "user", "content": "Tell me about metformin."},
        {"role": "assistant", "content": "Metformin may cause nausea."}
    ]

    session["summary"] = "Previous discussion about metformin."
    session["summarized_until"] = 0

    # 保存原始状态
    old_messages = session["messages"].copy()
    old_summary = session["summary"]
    old_summarized_until = session["summarized_until"]

    # TODO 1: 创建 fake_run_agent(context)
    # 返回 status = "max_steps_exceeded"
    def fake_run_agent(context, tool_registry=None, propagate_tool_exceptions = False):
        return {
            "answer": None,
            "trajectory": [],
            "messages": context,
            "status": "max_steps_exceeded",
        }

    # TODO 2: monkeypatch main.run_agent
    monkeypatch.setattr(main, "run_agent", fake_run_agent)   
    # TODO 3: 调用 main.chat(
    #     "session_A", "What drugs interact with it?"
    # )
    result = main.chat(
         "session_A", "What drugs interact with it?"
    )

    # TODO 4: 验证返回的 status
    assert result["status"] == "max_steps_exceeded"
    # TODO 5: 验证 messages、summary、
    # summarized_until 都恢复到原来的值
    assert  session["messages"] == old_messages
    assert  session["summary"] == old_summary
    assert  session["summarized_until"] == old_summarized_until


def test_session_rollback_on_timeout(monkeypatch):
    main.sessions.clear()

    session = main.get_or_create_session("session_A")
    session["messages"] = [
        {"role": "user", "content": "Tell me about metformin."},
        {"role": "assistant", "content": "Metformin may cause nausea."}
    ]

    old_messages = session["messages"].copy()

    def fake_run_agent(context, tool_registry=None, propagate_tool_exceptions = False):
        raise APITimeoutError(
            request=httpx.Request(
                "POST",
                "https://api.anthropic.com/v1/messages"
            )
        )

    # TODO 1: monkeypatch main.run_agent
    monkeypatch.setattr(main, "run_agent", fake_run_agent)   
    # TODO 2: 使用 pytest.raises(APITimeoutError)
    # 调用 main.chat()
    with pytest.raises(APITimeoutError):
        main.chat(
            "session_A", "What drugs interact with it?"
        )

    # TODO 3: 验证 session["messages"] == old_messages
    assert session["messages"] == old_messages

def test_rollback_after_summary_update(monkeypatch):
    main.sessions.clear()

    session = main.get_or_create_session("session_A")

    session["messages"] = [
        {"role": "user", "content": "Q1"},
        {"role": "assistant", "content": "A1"},
        {"role": "user", "content": "Q2"},
        {"role": "assistant", "content": "A2"}
    ]

    session["summary"] = ""
    session["summarized_until"] = 0

    # TODO 1: 保存原始 session 状态
    old_messages = session["messages"].copy()
    old_summary = session["summary"]
    old_summarized_until = session["summarized_until"]

    # TODO 2: Mock update_summary()
    # 让它返回 "Summary of Q1 and A1"
    def fake_update_summary(old_summary, messages_to_compress):
        return "Summary of Question 1 and Answer 1"

    # TODO 3: Mock run_agent()
    # 让它返回 max_steps_exceeded
    def fake_run_agent(context, tool_registry=None, propagate_tool_exceptions = False):
        return {
            "answer": None,
            "trajectory": [],
            "messages": context,
            "status": "max_steps_exceeded",
        }
    # TODO 4: 调用 chat()
    monkeypatch.setattr(main, "update_summary", fake_update_summary)   
    monkeypatch.setattr(main, "run_agent", fake_run_agent)
    result = main.chat(
        "session_A", "What drugs interact with it?"
    )   

    # TODO 5: Assert 三个字段全部恢复
    assert session["messages"] == old_messages
    assert session["summary"] == old_summary
    assert session["summarized_until"] == old_summarized_until