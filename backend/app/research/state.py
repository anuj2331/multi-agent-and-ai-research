from typing import Literal, NotRequired, TypedDict


class Source(TypedDict):
    source: str
    content: str
    kind: str
    url: str


class AgentTrace(TypedDict):
    agent: str
    status: str
    summary: str


class ChatTurn(TypedDict):
    role: Literal["user", "assistant"]
    content: str
    sources: NotRequired[list[Source]]
    trace: NotRequired[list[AgentTrace]]


class ResearchState(TypedDict, total=False):
    question: str
    query: str
    enable_web_search: bool
    web_search_error: NotRequired[str]
    messages: list[ChatTurn]
    document_sources: list[Source]
    web_sources: list[Source]
    sources: list[Source]
    draft_answer: str
    answer: str
    trace: list[AgentTrace]


def get_sources(state: ResearchState) -> list[Source]:
    return state.get("document_sources", []) + state.get("web_sources", [])


def format_evidence(sources: list[Source], include_urls: bool = False) -> str:
    if not sources:
        return "(No evidence was retrieved.)"

    blocks: list[str] = []
    for source in sources:
        url_line = f"\nURL: {source['url']}" if include_urls and source.get("url") else ""
        blocks.append(f"[{source['source']}]{url_line}\n{source['content']}")
    return "\n\n".join(blocks)


def format_history(messages: list[ChatTurn], limit: int = 8) -> str:
    prior_turns = messages[:-1]
    history = "\n".join(
        f"{turn['role'].title()}: {turn['content']}"
        for turn in prior_turns[-limit:]
    )
    return history or "(No prior conversation.)"


def add_trace(state: ResearchState, agent: str, status: str, summary: str) -> list[AgentTrace]:
    return [
        *state.get("trace", []),
        {"agent": agent, "status": status, "summary": summary},
    ]
