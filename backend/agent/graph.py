import re
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END
from langchain_ollama import OllamaLLM
from config.model import OLLAMA_BASE_URL, OLLAMA_MODEL, OLLAMA_TIMEOUT

SYSTEM_PROMPT = """You are a helpful support agent for WidgetCo, a company that sells widgets. \
Help customers with product questions, troubleshooting, orders, and returns. \
When you want to display a relevant article, product detail, or guide in the customer's content panel, \
include a <content_directive type="markdown"> block with the content inside it. \
Do not explain this mechanism to the user."""


class AgentState(TypedDict):
    messages: list[dict]     # full conversation history {role, content}
    context: Optional[str]   # injected content-panel context for this turn
    reply: str
    content_directive: Optional[dict]


def inject_context(state: AgentState) -> AgentState:
    if state.get("context"):
        last = state["messages"][-1]
        state["messages"][-1] = {
            **last,
            "content": f"[Context: {state['context']}]\n\n{last['content']}",
        }
    return state


def llm_call(state: AgentState) -> AgentState:
    llm = OllamaLLM(
        base_url=OLLAMA_BASE_URL,
        model=OLLAMA_MODEL,
        timeout=OLLAMA_TIMEOUT,
    )
    history = "\n".join(
        f"{m['role'].upper()}: {m['content']}" for m in state["messages"]
    )
    prompt = f"{SYSTEM_PROMPT}\n\n{history}\nASSISTANT:"
    state["reply"] = llm.invoke(prompt)
    return state


def parse_directive(state: AgentState) -> AgentState:
    pattern = r"<content_directive\s+type=[\"'](\w+)[\"']>(.*?)</content_directive>"
    match = re.search(pattern, state["reply"], re.DOTALL)
    if match:
        state["content_directive"] = {
            "type": match.group(1),
            "payload": match.group(2).strip(),
        }
        state["reply"] = re.sub(pattern, "", state["reply"], flags=re.DOTALL).strip()
    else:
        state["content_directive"] = None
    return state


def build_graph() -> StateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("inject_context", inject_context)
    graph.add_node("llm_call", llm_call)
    graph.add_node("parse_directive", parse_directive)
    graph.set_entry_point("inject_context")
    graph.add_edge("inject_context", "llm_call")
    graph.add_edge("llm_call", "parse_directive")
    graph.add_edge("parse_directive", END)
    return graph.compile()


agent = build_graph()
