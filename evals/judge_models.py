from typing import Literal, Self
from pydantic import BaseModel, Field, StrictStr, field_validator, model_validator



class ClaimEvaluation(BaseModel):
    text: str
    verdict: Literal[
        "supported",
        "unsupported",
        "contradicted"
    ]

class GroundingJudgeResult(BaseModel):
    score: Literal[0, 1, 2]
    reason: StrictStr = Field(min_length=1)
    claims: list[ClaimEvaluation]

    @field_validator("reason")
    @classmethod
    def validate_reason(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("reason cannot be blank")
        return value
    
    @model_validator(mode="after")
    def validate_consistency(self) -> Self:
        has_contradiction = any(
            claim.verdict != "supported"
            for claim in self.claims
        )

        if self.score == 2 and has_contradiction:
            raise ValueError(
                "Score 2 cannot contain contradicted claims"
            )

        return self

    