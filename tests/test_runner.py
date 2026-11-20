from evals.runner import extract_tool_results


def test_extract_tool_results():
    trajectory = [
        {
            "type": "tool_call",
            "tool_name": "get_drug_info",
            "tool_input": {"drug_name": "metformin"}
        },
        {
            "type": "tool_result",
            "tool_name": "get_drug_info",
            "result": {
                "name": "metformin",
                "side_effects": ["nausea", "diarrhea"]
            }
        }
    ]
    results = extract_tool_results(trajectory)

    assert len(results) == 1
    assert results[0]["tool_name"] == "get_drug_info"
    assert results[0]["result"]["side_effects"] == [
        "nausea", "diarrhea"
    ]