from main import run_agent
from services import AgentExecutionError

def drug_agent_adapter(history, message):
    context = history.copy()

    context.append({
        "role": "user",
        "content": message
    })

    result = run_agent(context)
    if result["status"] != "completed":
        raise AgentExecutionError(
            result["status"]
        )

    return result["answer"]
