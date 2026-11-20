from evals.judge import judge_grounding
def normalize_arguments(arguments: dict) -> dict:
    normalized = {}

    for key, value in arguments.items():
        if isinstance(value, str):
            normalized[key] = value.strip().lower()
        else:
            normalized[key] = value

    return normalized

def score_tool_selection(expected, trajectory):
    required_calls = expected.get("required_tools", [])

    actual_calls = [
        event
        for event in trajectory
        if event.get("type") == "tool_call"
    ]

    required_names = [
        call["name"]
        for call in required_calls
    ]

    actual_names = [
        call["tool_name"]
        for call in actual_calls
    ]

    if not required_names:
        max_calls = expected.get("max_tool_calls")
        passed = max_calls is None or len(actual_names) <= max_calls
    else:
        passed = all(
            name in actual_names
            for name in required_names
        )

    return {
        "passed": passed,
        "required_tools": required_names,
        "actual_tools": actual_names
    }

def score_tool_arguments(expected, trajectory):
    required_calls = expected.get("required_tools", [])

    actual_calls = [
        event
        for event in trajectory
        if event.get("type") == "tool_call"
    ]

    if not required_calls:
        return {
            "passed": None,
            "applicable": False,
            "matched": 0,
            "total": 0
        }

    matched = 0
    used_indices = set()

    for required in required_calls:
        expected_name = required["name"]
        expected_args = required.get("arguments", {})

        for i, actual in enumerate(actual_calls):
            if i in used_indices:
                continue

            if actual.get("tool_name") != expected_name:
                continue

            actual_args = actual.get("tool_input", {})
            if normalize_arguments(actual_args) == normalize_arguments(expected_args):
                matched += 1
                used_indices.add(i)
                break

    return {
        "passed": matched == len(required_calls),
        "matched": matched,
        "total": len(required_calls)
    }

def score_answer_facts(expected, answer):
    facts = expected.get("answer_facts", [])

    # Step 1: Handle cases without expected facts
    if not facts:
        return {
            "passed": None,
            "applicable": False,
            "coverage": None
        }

    # Step 2: Normalize the answer
    answer_text = (answer or "").lower()

    # Step 3: Find which expected facts appear
    matched = [
        # TODO
        fact
        for fact in facts
        if fact.lower() in answer_text
    ]

    # Step 4: Calculate coverage
    coverage = len(matched) / len(facts)

    # Step 5: Return detailed scores
    return {
        "passed": coverage == 1.0,
        "applicable": True,
        "coverage": coverage,
        "matched_facts": matched,
        "missing_facts": [
            fact for fact in facts
            if fact not in matched
        ]
    }

def score_grounding(
    question: str,
    agent_answer: str,
    tool_results: list[dict],
    client,
) -> dict:
    judge_result = judge_grounding(
        question=question,
        agent_answer=agent_answer,
        tool_results=tool_results,
        client=client,
    )

    return {
        "score": judge_result.score,
        "passed": judge_result.score == 2,
        "reason": judge_result.reason,
        "claims": [
            claim.model_dump()
            for claim in judge_result.claims
        ],
    }