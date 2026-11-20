import json
from pathlib import Path

from .harness import run_drug_agent
from .scorers import (
    score_tool_selection,
    score_tool_arguments,
    score_answer_facts,
    score_grounding,
)
from .judge import JudgeError 
from .report import build_report

DATASET_PATH = (
    Path(__file__).parent
    / "datasets"
    / "drug_agent_eval.json"
)


def load_dataset():
    with open(DATASET_PATH, "r") as f:
        return json.load(f)


def run_evaluation(judge_client = None):
    dataset = load_dataset()
    results = []

    for test_case in dataset:
        result = run_drug_agent(test_case)
        if result["status"] == "infrastructure_error":
            result["scores"] = {
                "tool_selection": {
                    "passed": None,
                    "not_applicable": False,
                    "not_evaluated": True
                },
                "tool_arguments": {
                    "passed": None,
                    "not_applicable": False,
                    "not_evaluated": True
                },
                "answer_facts": {
                    "passed": None,
                    "not_applicable": False,
                    "not_evaluated": True
                }
            }
            results.append(result)
            continue
        selection_score = score_tool_selection(
            expected = test_case["expected"],
            trajectory = result["trajectory"]
        )
        argument_score = score_tool_arguments(
            expected = test_case["expected"],
            trajectory = result["trajectory"]
        )
        fact_score = score_answer_facts(
            expected = test_case["expected"],
            answer = result["answer"]            
        )
        tool_results = extract_tool_results(result["trajectory"])
        grounding_score = {
            "score": None,
            "passed": None,
            "not_evaluated": True,
        }

        if judge_client is not None:
            try:
                grounding_score = score_grounding(
                    question=test_case["input"],
                    agent_answer=result["answer"],
                    tool_results=tool_results,
                    client=judge_client,
                )
                grounding_score["not_evaluated"] = False

            except JudgeError as e:
                grounding_score = {
                    "score": None,
                    "passed": None,
                    "not_evaluated": True,
                    "error_type": type(e).__name__,
                    "reason": str(e),
                }


        result["scores"] = {
            "tool_selection": selection_score,
            "tool_arguments": argument_score,
            "answer_facts": fact_score,
            "grounding": grounding_score,
        }
        results.append(result)
    report = build_report(results)

    for result in results:
        print(
            result["test_case_id"],
            result["scores"]["answer_facts"]
        )
    return report


def extract_tool_results(trajectory: list[dict]) -> list[dict]:
    return [
        {
            "tool_name": event["tool_name"],
            "result": event["result"],
        }
        for event in trajectory
        if event.get("type") == "tool_result"
    ]


if __name__ == "__main__":
    report = run_evaluation()
    print(json.dumps(report, indent= 2))
    
