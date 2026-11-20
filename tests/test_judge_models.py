from evals.judge_models import GroundingJudgeResult
from pydantic import ValidationError
import pytest

def test_valid_grounding_judge_result():
    result = GroundingJudgeResult(
        score=2,
        reason="All factual claims are supported.",
        claims=[
            {
                "text": "Metformin may cause nausea.",
                "verdict": "supported"
            }
        ]
    )

    assert result.score == 2
    assert result.claims[0].verdict == "supported"


def test_blank_reason_rejected():
    with pytest.raises(ValidationError):
        GroundingJudgeResult(
            score=2,
            reason="   ",
            claims=[]
        )
 
def test_score_two_with_contradiction_rejected():
    with pytest.raises(ValidationError):
        GroundingJudgeResult(
            score=2,
            reason="All claims are grounded.",
            claims=[
                {
                    "text": "Metformin never causes diarrhea.",
                    "verdict": "contradicted"
                }
            ]
        )

def test_score_two_with_unsupported_rejected():
    with pytest.raises(ValidationError):
        GroundingJudgeResult(
            score=2,
            reason="All claims are grounded.",
            claims=[
                {
                    "text": "Metformin causes mild dizziness.",
                    "verdict": "unsupported"
                }
            ]
        )

def test_score_one_with_unsupported_claim_accepted():
    result = GroundingJudgeResult(
        score=1,
        reason="One non-critical claim is unsupported.",
        claims=[
            {
                "text": "Metformin may cause nausea.",
                "verdict": "supported"
            },
            {
                "text": "Metformin may cause mild dizziness.",
                "verdict": "unsupported"
            }
        ]
    )

    assert result.score == 1
    assert len(result.claims) == 2
