"""OpenTelemetry GenAI semantic-convention attribute names (status: Development; pinned here)."""
GEN_AI_OPERATION = "gen_ai.operation.name"        # invoke_agent | execute_tool | chat | create_agent
GEN_AI_AGENT_ID = "gen_ai.agent.id"
GEN_AI_AGENT_NAME = "gen_ai.agent.name"
GEN_AI_TOOL_NAME = "gen_ai.tool.name"
GEN_AI_TOOL_CALL_ID = "gen_ai.tool.call.id"
GEN_AI_REQUEST_MODEL = "gen_ai.request.model"
GEN_AI_INPUT_TOKENS = "gen_ai.usage.input_tokens"
GEN_AI_OUTPUT_TOKENS = "gen_ai.usage.output_tokens"
GEN_AI_CONVERSATION_ID = "gen_ai.conversation.id"
GEN_AI_PROVIDER = "gen_ai.provider.name"          # gcp.vertex_ai
ENDUSER_ID = "enduser.id"

OPERATION_TO_EVENT = {
    "invoke_agent": "a2a_call",
    "execute_tool": "tool_call",
    "chat": "model_call",
    "generate_content": "model_call",
    "create_agent": "agent_created",
}
