import json
from pathlib import Path

DATASET_PATH = (
    Path(__file__).parent.parent
    /"evals"
    / "datasets"
    / "drug_agent_eval.json"
)

def load_dataset():
    with open(DATASET_PATH, "r") as f:
        return json.load(f)

def test_expected_facts_exist_in_fixtures():
    dataset = load_dataset()

    for case in dataset:
        facts = case.get("expected", {}).get("answer_facts", [])
        fixtures = case.get("fixtures", {})

        fixture_text = str(fixtures).lower()

        for fact in facts:
            assert fact.lower() in fixture_text, (
                f"{case['id']}: missing '{fact}' in fixtures"
            )