"""LangGraph on-call agent: guard_input -> agent <-> tools -> guard_tools ... -> guard_output."""

import os

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from app import guardrails
from app.metrics import record
from app.prompts import SYSTEM_PROMPT, TOOL_BUDGET, WRAP_UP


def text_of(content) -> str:
    """MCP tool results arrive as content blocks; flatten them to plain text."""
    if isinstance(content, list):
        return "\n".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
    return str(content)


def build_llm() -> ChatOpenAI:
    """All LLM calls go through the Bifrost gateway (routing, fallback, cache, logs, traces)."""
    return ChatOpenAI(
        base_url=os.getenv("LLM_BASE_URL", "http://localhost:8081/v1"),
        api_key=os.getenv("LLM_API_KEY", "not-needed"),
        model=os.getenv("LLM_MODEL", "vertex/gemini-3-flash-preview"),
        temperature=0,
        timeout=120,
        extra_body={"fallbacks": [os.getenv("LLM_FALLBACK", "vertex/gemini-3.1-pro-preview")]},
        default_headers={"x-bf-cache-key": "oncall-agent"},
    )


def build_agent(tools: list):
    writer = build_llm()  # same model, but without tools: it can only write
    llm = writer.bind_tools(tools)

    def guard_input(state: MessagesState) -> dict:
        if guardrails.is_injection(state["messages"][-1].content):
            return {
                "messages": [AIMessage("Blocked by input guardrail: prompt injection detected.")]
            }
        return {}

    def agent(state: MessagesState) -> dict:
        used = sum(1 for m in state["messages"] if m.type == "tool")
        if used >= TOOL_BUDGET:
            msgs = [SystemMessage(SYSTEM_PROMPT), *state["messages"], HumanMessage(WRAP_UP)]
            return {"messages": [writer.invoke(msgs)]}
        reply = llm.invoke([SystemMessage(SYSTEM_PROMPT), *state["messages"]])
        for call in reply.tool_calls:
            record("tool_call", tool=call["name"])
        return {"messages": [reply]}

    def guard_tools(state: MessagesState) -> dict:
        """Scrub the tool results just added (same message id -> replaced in state)."""
        scrubbed = []
        for msg in reversed(state["messages"]):
            if msg.type != "tool":
                break
            clean = guardrails.scrub_tool_output(text_of(msg.content))
            scrubbed.insert(0, msg.model_copy(update={"content": clean}))
        return {"messages": scrubbed}

    def guard_output(state: MessagesState) -> dict:
        last = state["messages"][-1]
        return {
            "messages": [last.model_copy(update={"content": guardrails.safe_answer(last.content)})]
        }

    def route_input(state: MessagesState) -> str:
        return END if isinstance(state["messages"][-1], AIMessage) else "agent"

    graph = StateGraph(MessagesState)
    graph.add_node("guard_input", guard_input)
    graph.add_node("agent", agent)
    graph.add_node("tools", ToolNode(tools))
    graph.add_node("guard_tools", guard_tools)
    graph.add_node("guard_output", guard_output)
    graph.add_edge(START, "guard_input")
    graph.add_conditional_edges("guard_input", route_input, ["agent", END])
    graph.add_conditional_edges("agent", tools_condition, {"tools": "tools", END: "guard_output"})
    graph.add_edge("tools", "guard_tools")
    graph.add_edge("guard_tools", "agent")
    graph.add_edge("guard_output", END)
    return graph.compile()
