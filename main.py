import os

from anthropic import Anthropic
from dotenv import load_dotenv
from tools import get_drug_info, get_drug_interactions, get_drug_interactions_result, cached_get_drug_info
import json
import time
from observability import log_event

load_dotenv()

client = Anthropic(
    api_key = os.getenv("ANTHROPIC_API_KEY")
)
messages = [
    {
        "role": "user", 
        "content": "Tell me about metformin?"
    },
    {
        "role": "user", 
        "content": "What about its interacions?"

    }
]
# ROUTES = [
#     "drug_info",
#     "drug_interaction",
#     "complex_multi_step",
# ]
# SYSTEM_INSTRUCTION = """
#     You are a router.Classify the user's request into exactly one route: 
#     - drug_info: questions about drug side effects or general drug information 
#     - drug_interaction: questions about interactions with other drugs/substances
#     - complex_multi_step: requests that require multiple categories or multiple steps Return only the route name.
#     """

#Tell LLM what tools we have and what params need to be passed 
TOOL_SCHEMAS = [
    {
        "name": "get_drug_info",
        "description": "get the side effect of that drug",
        "input_schema":{
        #    mean the entire tool arguments/inputs is a JSON object as a whole 
            "type": "object",
            # what is inside the object
            "properties": {
                "drug_name": {
                    "type": "string",
                    "description": "name of the drug",
                }
            },
            "required": ["drug_name"], 
        },
    },
    {
        "name": "get_drug_interactions",
        "description": "Get drugs or substances that may interact with a given drug.",
        "input_schema":{
            "type": "object",
            "properties": {
                "drug_name": {
                    "type": "string",
                    "description": "name of the drug",
                }
            },
            "required": ["drug_name"], 
        }
    },
    {
        "name": "get_drug_interactions_result", 
        "description": "Get the result of the interaction between the drug and other substances.",
        "input_schema":{
            "type": "object",
            "properties": {
                "drug_name": {
                    "type": "string",
                    "description": "name of the drug",
                },
                "interactions": {
                    "type": "string",
                    "description": "the substance interacts with the drug",
                }
            },
            "required": ["drug_name", "interactions"], 
        }
    }
]

#which function should run
TOOL_REGISTRY ={
    "get_drug_info": cached_get_drug_info,
    "get_drug_interactions": get_drug_interactions,
    "get_drug_interactions_result": get_drug_interactions_result
}
# def route_request(user_input: str):
#     messages = [
#         {
#             "role":"user",
#             "content": user_input 
#         }
#     ]
#     request = {
#         "model": "claude-haiku-4-5-20251001",
#         "max_tokens": 1024,
#         "system": SYSTEM_INSTRUCTION,
#         "messages": messages,
#     }

#     response = client.messages.create(**request)
#     route = response.content[0].text.strip()
#     return route

# def run_drug_interaction_workflow(drug_name: str):
#     interaction_data = get_drug_interactions(drug_name)
#     interactions = interaction_data["interactions"]
#     results = []
#     for interaction in interactions:
#         result = get_drug_interactions_result(drug_name, interaction)
#         results.append(result)
#     return {
#         "drug_name": drug_name,
#         "interaction": interactions,
#         "results": results,
#     }
# print(run_drug_interaction_workflow("metformin"))


# ALLOWED_TOOLS = {
#     "get_drug_info",
#     "get_drug_interactions",
#     "get_drug_interactions_result",
# }

# ALLOWED_ACTIONS = {
#     "get_drug_info",
#     "get_drug_interactions",
#     "get_drug_interactions_result",
#     "synthesize",
# }


# PLANNER_INSTRUCTION = """
# You are a planner.

# Create a short ordered plan for the user's goal.

# You may only use these actions:
# - get_drug_info
# - get_drug_interactions
# - get_drug_interactions_result
# - synthesize

# Return JSON only in this format:

# {
#   "steps": [
#     {
#       "step": 1,
#       "action": "get_drug_interactions"
#     }
#   ]
# }
# """

# execution_state = {
#     "drug_name": "metformin",
#     "interactions": None,
#     "interaction_results": []
# }

# def create_plan(user_input: str):
#     message = [
#         {
#         "role": "user",
#         "content": user_input,
#     }
#     ]

#     request = {
#         "model": "claude-haiku-4-5-20251001",
#         "max_tokens": 1024,
#         "system": PLANNER_INSTRUCTION,
#         "messages": message,
#     }

#     response = client.messages.create(**request)
#     raw_plan = response.content[0].text.strip()

#     if raw_plan.startswith("```json"):
#         raw_plan = raw_plan[len("```json"):]

#     if raw_plan.endswith("```"):
#         raw_plan = raw_plan[:-3]

#     raw_plan = raw_plan.strip()

#     plan = json.loads(raw_plan)
#     return plan

# plan = create_plan(
#     "Find metformin's interactions and explain the effect of each interaction."
# )

# def validate_plan(plan):
#     if "steps" not in plan:
#         return False, "Missing steps"

#     for step in plan["steps"]:
#         action = step.get("action")

#         if action not in ALLOWED_ACTIONS:
#             return False, f"Disallowed action: {action}"

#     return True, None

# is_valid, error = validate_plan(plan)
# print(plan)
# print(is_valid, error)

# def synthesize(execution_state):
#     messages = [
#         {
#             "role": "user",
#             "content": f"""
#             Answer the user's question using only this execution state:

#             {execution_state}

#             Do not add information that is not present in the state.
#             """
#         }
#     ]

#     response = client.messages.create(
#         model="claude-haiku-4-5-20251001",
#         max_tokens=500,
#         messages=messages
#     )

#     return response.content[0].text

# def execute_plan(plan, execution_state):
#     for step in plan["steps"]:
#         action = step["action"]

#         if action == "get_drug_interactions":
#             result = get_drug_interactions(execution_state["drug_name"])
#             execution_state["interactions"] = result["interactions"]
#         elif action == "get_drug_interactions_result":
#             if not interactions:
#                 continue
#             for interaction in execution_state["interactions"]:
#                 result = get_drug_interactions_result(execution_state["drug_name"], interaction)
#                 execution_state["interaction_results"].append(result)

#         elif action == "synthesize":
#             return synthesize(execution_state)
# print(execute_plan(plan, execution_state))

MAX_MESSAGES = 3

sessions = {}

def get_or_create_session(session_id: str):
    if session_id not in sessions:
        sessions[session_id] = {
            "messages": [],
            "summary": "",
            "summarized_until": 0
        }

    return sessions[session_id]

def update_summary(old_summary, messages_to_compress):
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=300,
        messages=[
            {
                "role": "user",
                "content": f"""
Update the existing conversation summary using the new messages.

Existing summary:
{old_summary}

New messages:
{messages_to_compress}

Keep only information that may matter for future turns:
- current topic
- important facts
- user preferences
- unresolved questions
- important results

Return a concise updated summary.
"""
            }
        ]
    )

    return response.content[0].text

def build_context(session):
    # TODO
    messages = session["messages"]
    summarized_until = session["summarized_until"]
    summary = session["summary"]
    cut_off = max(0, len(messages) - MAX_MESSAGES)
    if cut_off > summarized_until:
        new_old_messages = messages[summarized_until: cut_off]
        session["summary"] = update_summary(summary, new_old_messages)
        session["summarized_until"] = cut_off
    recent_messages = messages[cut_off:]
    context = []

    if session["summary"]:
        context.append({
            "role": "user",
            "content": f"Conversation summary:\n{session['summary']}"
        })

    context.extend(recent_messages)

    return context


# memory_store = {
#     "answer_style": {
#         "value": "concise",
#         "updated_at": "2025-01-01"
#     },
#     "python_learning": {
#         "value": True,
#         "updated_at": "2026-09-01"
#     }
# }

# def upsert_memory(key, value, updated_at):
#     existing = memory_store.get(key)

#     if existing is not None:
#         if updated_at <= existing["updated_at"]:
#             return False

#     memory_store[key] = {
#         "value": value,
#         "updated_at": updated_at
#     }

#     return True

# upsert_memory("answer_style", "detailed", "2026-10-07")

# upsert_memory("answer_style", "concise", "2025-01-01")

# print(memory_store)

# def build_context(messages):
#     global conversation_summary, summarized_until
#     cut_off = max(0, len(messages) - MAX_MESSAGES)
#     if cut_off > summarized_until:
#         new_old_messages = messages[summarized_until:cut_off]
#         recent_messages = messages[cut_off:]
#         conversation_summary = update_summary(conversation_summary, new_old_messages)
#         print("cut_off:", cut_off)
#         print("summarized_until:", summarized_until)
#         print("new old messages:", new_old_messages)
#         summarized_until = cut_off

#     context = []
#     recent_messages = messages[cut_off:]

#     if conversation_summary:
#         context.append({
#             "role": "user",
#             "content": f"Conversation summary: \n{conversation_summary}"
#         })
#     context.extend(recent_messages)
#     return context 


# def chat(user_input: str):
#     messages.append({
#         "role": "user",
#         "content": user_input
#     })
    
#     context = build_context(messages)
#     response = client.messages.create(
#         model="claude-haiku-4-5-20251001",
#         max_tokens=500,
#         messages=context
#     )

#     print("Input tokens:", response.usage.input_tokens)
#     print("Output tokens:", response.usage.output_tokens)

#     messages.append({
#         "role": "assistant",
#         "content": response.content
#     })

#     return response.content[0].text

# messages = []

# print(chat("Tell me about metformin."))
# print(chat("What about its interactions?"))
# print(chat("Summarize what we have discussed so far."))
# print(route_request(
#     "what are the side effects of metformin?"
# ))
# print(route_request(
#     "what substance interact with metformin?"
# ))
# print(route_request(
#     "tell me the side effects and interaction of metformin."
# ))

def execute_tool(tool_name, tool_input, tool_function):
    start = time.monotonic()
    status = "success"

    try:
        return tool_function(**tool_input)

    except Exception:
        status = "error"
        raise

    finally:
        duration_ms = (time.monotonic() - start) * 1000

        log_event(
            "tool_execution_completed",
            tool_name=tool_name,
            duration_ms=round(duration_ms, 2),
            status=status
        )
        
def run_agent(context, tool_registry = None, propagate_tool_exceptions=()):
    #context 是由session 的history 构建，agent 内部可能会追加临时消息。So we make a copy to not modify the context directly. 
    messages = context.copy()
    registry = (
        TOOL_REGISTRY 
        if tool_registry is None
        else tool_registry
    )

    max_step = 5
    step = 0 
    trajectory = []
    seen_tool_call_set = set()
    while step < max_step : 
        step += 1 

        request = {
            "model": "claude-haiku-4-5-20251001",
            "max_tokens": 1024,
            "messages": messages,
            "tools": TOOL_SCHEMAS,
        }

        response = client.messages.create(**request)
        # TODO 1: 保存 assistant response
        # TODO 2: 处理 tool_use
        # TODO 3: 执行工具并追加 tool_result
        # TODO 4: 没有 tool_use 时返回最终回答
        messages.append({
            "role":"assistant",
            "content": response.content
        })

        has_tool_use = False
        tool_results = []
        for block in response.content:
            if block.type == "tool_use":
                has_tool_use = True
                tool_call = block
                tool_name = tool_call.name
                tool_input = tool_call.input
                tool_id = tool_call.id

                trajectory.append({
                    "step": step,
                    "type": "tool_call",
                    "tool_name": tool_name,
                    "tool_input": tool_input
                })

                tool_function = registry.get(tool_name)
                signature = (
                    tool_name,
                    #json 字符串可以被hash, list 不能被hash
                    json.dumps(tool_input, sort_keys=True)
                )
                if tool_function is None: 
                    result = {
                        "error": f"Unknown tool: {tool_name}"
                    } 
                else:
                    if signature in seen_tool_call_set:
                        result = {
                            "status": "error",
                            "error_type": "repeated_tool_call",
                            "message": "This exact tool call has already been executed."
                        }
                    else:
                        seen_tool_call_set.add(signature)
                        try: 
                            result = execute_tool(
                                    tool_name,
                                    tool_input,
                                    tool_function=tool_function
                                )
                        except TypeError as e:
                            result = {
                                "status": "error",
                                "error_type":"invalid_arguments",
                                "message": str(e)
                            }
                        except Exception as e:
                            if isinstance(e, propagate_tool_exceptions):
                                raise

                            result = {
                                "status": "error",
                                "error_type": "tool_execution_error",
                                "message": str(e)
                            }
                    # **会把dictionary展开成keyword arguments, 相当于get_drug_info{drug_name ="metformin"}
                trajectory.append({
                    "step": step,
                    "type": "tool_result",
                    "tool_name": tool_name,
                    "result": result
                })
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tool_id,
                    "content": json.dumps(result, ensure_ascii=False, default=str)
                })
        if not has_tool_use:
            answer = "\n".join(
                block.text
                for block in response.content
                if block.type == "text"
            ).strip()
            if not answer:
                return {
                    "answer": None,
                    "trajectory": trajectory,
                    "messages": messages,
                    "status": "empty_response",
                }
            trajectory.append({
                    "step": step,
                    "type": "final_answer",
                    "text": answer 
            })

            return {
                "answer": answer,
                "trajectory": trajectory,
                "messages": messages,
                "status": "completed",
            }
        messages.append({
            "role":"user",
            "content": tool_results
        })

    return {
        "answer": None,
        "trajectory": trajectory,
        "messages": messages,
        "status": "max_steps_exceeded",
    }

def chat(session_id: str, user_input: str, tool_registry = None, propagate_tool_exceptions=()):
    # TODO
    session = get_or_create_session(session_id)

    #save state before modification
    old_messages = session["messages"].copy()
    old_summary = session["summary"]
    old_summarized_until = session["summarized_until"]

    session["messages"].append({
        "role": "user",
        "content": user_input
    })

    try: 
        context = build_context(session)
        result = run_agent(context, tool_registry, propagate_tool_exceptions)

        if result["status"] != "completed":
            ## Need roll back the user message if the agent is failed
            session["messages"] = old_messages
            session["summary"] = old_summary
            session["summarized_until"] = old_summarized_until
            return result

        session["messages"].append({
            "role": "assistant",
            "content": result["answer"]
        })

        return result 
    
    except Exception:
        session["messages"] = old_messages
        session["summary"] = old_summary
        session["summarized_until"] = old_summarized_until
        raise

if __name__ =="__main__":
    result1 = chat("session_A", "What are the side effects of metformin?")
    print(result1["answer"])
    print(result1["trajectory"])

    result2 = chat("session_A", "What drugs interact with it?")
    print(result2["answer"])
    print(result2["trajectory"])



    
