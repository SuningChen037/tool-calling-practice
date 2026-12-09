import uuid
from main import (chat, TOOL_REGISTRY)


class MissingFixtureError(ValueError):
    pass 

def match_fixture(cases, actual_args):
    for case in cases:
        if case["arguments"] == actual_args:
            return case["result"]

    raise MissingFixtureError(
        f"No fixture matches arguments:{actual_args}"
    )

def build_fixture_registry(test_case):
    registry = {}
    fixtures = test_case.get("fixtures", {})

    for tool_name, fixture_cases in fixtures.items():

        if tool_name not in TOOL_REGISTRY:
            raise ValueError(f"Unknown fixture tool: {tool_name}")

        def mock_tool(_cases = fixture_cases, **kwargs):
            return match_fixture(_cases, kwargs)
        registry[tool_name] = mock_tool

    for tool_name in TOOL_REGISTRY: 
        if tool_name not in registry:
            def missing_fixture_tool(_name = tool_name, **kwasrgs):
                raise ValueError(f"No fixture for tool: {_name}")
            
            registry[tool_name] = missing_fixture_tool


    return registry

def run_drug_agent(test_case: dict) -> dict:
    session_id = f"eval-{uuid.uuid4()}"

    fixture_registry = build_fixture_registry(test_case)
    
    print(
    "FIXTURE RESULT:",
    fixture_registry["get_drug_info"](drug_name="metformin")
    )
    try:
        result = chat(
            session_id=session_id,
            user_input=test_case["input"],
            tool_registry = fixture_registry,
            propagate_tool_exceptions = (MissingFixtureError,)
        )


    except MissingFixtureError as e: 
        return {
            "test_case_id": test_case["id"],
            "session_id": session_id,
            "answer": None,
            "trajectory": [],
            "status": "infrastructure_error",
            "error_type": "missing_fixture",
            "error_message": str(e)
        }
    return {
        "test_case_id": test_case["id"],
        "session_id": session_id,
        "answer": result.get("answer"),
        "trajectory": result.get("trajectory", []),
        "status": result.get("status")
    }