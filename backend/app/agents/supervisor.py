from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from app.research.state import ResearchState, add_trace


async def run_supervisor(state: ResearchState, model: Runnable) -> dict:
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are the supervisor agent. Convert the question into one concise, focused "
                "research query. Preserve important entities and return only the query.",
            ),
            ("human", "{question}"),
        ]
    )
    result = await (prompt | model).ainvoke({"question": state["question"]})
    query = str(result.content).strip() or state["question"]
    return {
        "query": query,
        "trace": add_trace(
            state,
            "Supervisor",
            "complete",
            "Prepared a focused research query.",
        ),
    }
