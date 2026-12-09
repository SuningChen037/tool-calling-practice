from evals.harness import (
    build_fixture_registry,
    match_fixture,
    run_drug_agent
)
import pytest
from types import SimpleNamespace
import main

def test_fixture_registry():
    test_case = {
        "fixtures": {
            "get_drug_info":[
                {
                    "arguments": {"drug_name": "metformin"},
                    "result": {"side_effects": ["nausea"]}
                }
            ],
            "get_drug_interactions": [{
                "arguments": {"drug_name": "metformin"},
                "result": { "interactions": ["alcohol"]}
            }
            ]
        }
    }

    registry = build_fixture_registry(test_case)

    info = registry["get_drug_info"](drug_name="metformin")
    interactions = registry["get_drug_interactions"](
        drug_name="metformin"
    )

    assert info == {"side_effects": ["nausea"]}
    assert interactions == {"interactions": ["alcohol"]}

def test_match_fixture():
    cases = [
    {
        "arguments": {"drug_name": "metformin"},
        "result": {"side_effects": ["nausea"]}
    },
    {
        "arguments": {"drug_name": "ibuprofen"},
        "result": {"side_effects": ["stomach pain"]}
    }
    ]
    result = match_fixture(cases, {"drug_name": "ibuprofen"})
    assert result == {"side_effects": ["stomach pain"]}

def test_unavailable_arg_match_fixture():
    cases = [
    {
        "arguments": {"drug_name": "metformin"},
        "result": {"side_effects": ["nausea"]}
    },
    {
        "arguments": {"drug_name": "ibuprofen"},
        "result": {"side_effects": ["stomach pain"]}
    }
    ]
    with pytest.raises(ValueError, match = "No fixture matches arguments"):
        match_fixture(cases, {"drug_name": "aspirin"})

def test_registry_matches_arguments():
    test_case = {
        "fixtures": {
            "get_drug_info": [
                {
                    "arguments": {"drug_name": "metformin"},
                    "result": {"side_effects": ["nausea"]}
                },
                {
                    "arguments": {"drug_name": "ibuprofen"},
                    "result": {"side_effects": ["stomach pain"]}
                }
            ]
        }
    }

    registry = build_fixture_registry(test_case)

    result = registry["get_drug_info"](
        drug_name="ibuprofen"
    )

    assert result == {
        "side_effects": ["stomach pain"]
    }

def test_harness_injects_fixtures(monkeypatch):
    test_case = {
        "id": "drug_integration_001",
        "input": "What are the side effects of metformin?",
        "fixtures": {
            "get_drug_info": [
                {
                    "arguments": {"drug_name": "metformin"},
                    "result": {
                        "name": "metformin",
                        "side_effects": ["TEST_FIXTURE_ONLY"]
                    }
                }
            ]
        }
    }

    # TODO 1: Mock Claude's two responses
    def fake_tool_response(tool_name, tool_input, tool_id):
        return SimpleNamespace(
            content = [
                SimpleNamespace(
                    type = "tool_use",
                    name = tool_name,
                    input = tool_input,
                    id = tool_id
                )
            ],
            stop_reason = "tool_use",
        )

    tool_response = fake_tool_response(
        "get_drug_info",
        {"drug_name": "metformin"},
        "tool_001"
    )

    final_response = SimpleNamespace(
        content=[
            SimpleNamespace(
                type="text",
                text="Metformin may cause TEST_FIXTURE_ONLY."
            )
        ],
        stop_reason="end_turn"
    )

    responses = iter([tool_response, final_response])

    def fake_create(**kwargs):
        return next(responses)

    monkeypatch.setattr(main.client.messages, "create", fake_create)
    # TODO 2: monkeypatch main.client.messages.
    # create

    result = run_drug_agent(test_case)

    # TODO 3: Verify the agent completed
    assert result["status"] == "completed"

    # TODO 4: Extract tool_result events
    tool_results = [
        event
        for event in result["trajectory"]
        if event["type"] == "tool_result"
    ]

    # TODO 5: Verify the fixture was used
    print("STATUS:", result["status"])
    print("TRAJECTORY:", result["trajectory"])
    print("TOOL RESULTS:", tool_results)
    assert any(
        "TEST_FIXTURE_ONLY" in str(event["result"])
        for event in tool_results
    )

def test_unmocked_tool_is_blocked():
    test_case = {
        "fixtures": {
            "get_drug_info": [
                {
                    "arguments": {"drug_name": "metformin"},
                    "result": {"side_effects": ["nausea"]}
                }
            ]
        }
    }

    registry = build_fixture_registry(test_case)

    with pytest.raises(ValueError, match="No fixture"):
        registry["get_drug_interactions"](
            drug_name="metformin"
        )

def test_missing_fixture_raises():
    cases = [
        {
            "arguments": {"drug_name": "metformin"},
            "result": {"side_effects": ["nausea"]}
        }
    ]

    with pytest.raises(ValueError):
        match_fixture(
            cases,
            {"drug_name": "ibuprofen"}
        )

