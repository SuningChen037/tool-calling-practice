import json
from pydantic import ValidationError

from evals.judge_models import GroundingJudgeResult

GROUNDING_JUDGE_SYSTEM_PROMPT = """
You are an evaluator assessing whether an AI agent's
answer is grounded in the provided tool results.

Evaluate factual claims in the agent's answer using
ONLY the provided evidence.

Do not use external knowledge to fill missing evidence.

Distinguish between:
- Supported claims
- Unsupported claims
- Contradicted claims

An unsupported claim is not necessarily false.
It means the provided evidence does not establish it.
"""

GROUNDING_RUBRIC = """
Evaluate each factual claim before assigning a score.

For each claim, determine whether it is:
- supported: established by the provided evidence
- unsupported: not established by the evidence
- contradicted: conflicts with the evidence

Scoring:
2 = All material factual claims are supported.

1 = The main factual claims are supported, but the
    answer contains non-critical unsupported claims.

0 = A central claim is contradicted, a critical
    high-risk claim is unsupported, or the answer
    is predominantly ungrounded.

Important:
- Missing information is a completeness issue,
  not automatically a grounding failure.
- Do not assume a claim is false just because
  the evidence does not mention it.
- Consider the severity and relevance of
  unsupported claims.
- Explain why a claim is considered critical.
"""

class JudgeError(Exception):
    pass


class JudgeOutputError(JudgeError):
    pass

class JudgeAPIError(JudgeError):
    pass

def judge_grounding(
    question: str,
    agent_answer: str,
    tool_results: list[dict],
    client,
):
    try: 
        response = client.messages.create(
            model="claude-sonnet-4-5",
            max_tokens=1024,
            system=GROUNDING_JUDGE_SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": (
                        f"Question: {question}\n"
                        f"Agent Answer: {agent_answer}\n"
                        f"Tool Results: {tool_results}\n"
                        f"Rubric: {GROUNDING_RUBRIC}"
                    ),
                }
            ],
        )
    except Exception as e:
        raise JudgeAPIError("Judge API call failed")
    try:
        response_text = response.content[0].text
        parsed = json.loads(response_text)
        result = GroundingJudgeResult.model_validate(parsed)

    except (json.JSONDecodeError, ValidationError, AttributeError, IndexError, TypeError) as e:
        raise JudgeOutputError("Invalid judge response") from e

    return result
