# Drug Agent Architecture

## Agent Loop 
User->Claude->tool_call->Backend Validation->Tool Execution->tool_result->State Update -> Claude -> Final Answer/Next Action 

## State 会影响接下来的control flow
 - message
 - steps
 - seen_tool_call_set

## Error Handling
 - unknown_tool
 - bad_arguments
 - tool_execution_error
 - repeated_tool_call 

## stoping condition 
 - max_steps
 - final_answer

## Obervability
trajectory:
action -> observation -> action -> observation -> final answer

## Context Management
1. State
Each session maintains its own conversation history (messages), rolling summary (summary), and compression boundary (summarized_until). Session-specific state prevents conversations from different users or sessions from sharing context.
2. Compression
Rolling summarization is triggered when the number of messages outside the recent-message window exceeds the previously summarized boundary. The summarized_until index tracks which messages have already been incorporated into the summary, preventing duplicate summarization.
3. Trade-offs
Recent messages are preserved in their original form because summarization can lose important details, such as specific user instructions, tool results, and unresolved questions. Older messages are compressed to reduce the amount of conversation history sent to the LLM.
4. Limitations
* The current implementation uses message count rather than token count, so it does not guarantee that the LLM context stays within its token budget.
* Tool-calling conversations do not necessarily follow a simple user-assistant alternation. Compression must preserve complete tool-use and tool-result sequences.
* Session state is stored in an in-memory Python dictionary and is lost when the process restarts.
* The full message history remains in memory even after summarization; compression currently reduces prompt size rather than storage usage.