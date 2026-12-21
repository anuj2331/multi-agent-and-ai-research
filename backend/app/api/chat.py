from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, Request

from app.agents.researcher import run_researcher
from app.auth import require_user
from app.config import get_settings
from app.database.thread_store import get_thread as get_saved_thread, save_thread
from app.research.general_chat import answer_general_question
from app.research.state import ChatTurn
from app.schemas.requests import ChatRequest
from app.schemas.responses import AgentEvent, ChatResponse, SourceDocument, ThreadResponse

router = APIRouter(dependencies=[Depends(require_user)])


@router.post("/chat", response_model=ChatResponse)
@router.post("/research", response_model=ChatResponse, include_in_schema=False)
async def chat(payload: ChatRequest, request: Request) -> ChatResponse:
    thread_id = payload.thread_id or str(uuid4())
    try:
        settings = get_settings()
        previous_thread = await get_saved_thread(settings, thread_id)
        messages: list[ChatTurn] = (
            previous_thread["messages"] if previous_thread is not None else []
        )
        messages.append({"role": "user", "content": payload.question})
        result = await request.app.state.research_assistant.ainvoke(
            {
                "question": payload.question,
                "enable_web_search": payload.enable_web_search,
                "document_sources": [],
                "web_sources": [],
                "sources": [],
                "trace": [],
                "messages": messages,
            }
        )
        await save_thread(
            settings,
            thread_id,
            payload.question,
            result["answer"],
            result["messages"],
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"Research service error: {exc}",
        ) from exc
    return ChatResponse(
        thread_id=thread_id,
        answer=result["answer"],
        sources=[SourceDocument(**source) for source in result.get("sources", [])],
        trace=[AgentEvent(**event) for event in result.get("trace", [])],
    )


@router.post("/general-chat", response_model=ChatResponse)
async def general_chat(payload: ChatRequest, request: Request) -> ChatResponse:
    thread_id = payload.thread_id or str(uuid4())
    try:
        settings = get_settings()
        previous_thread = await get_saved_thread(settings, thread_id)
        messages: list[ChatTurn] = (
            previous_thread["messages"] if previous_thread is not None else []
        )
        messages.append({"role": "user", "content": payload.question})
        search_result = await run_researcher(
            {"query": payload.question, "trace": []},
            settings,
        )
        web_sources = search_result.get("web_sources", [])
        if not web_sources:
            search_status = search_result.get(
                "web_search_error",
                "No matching web results were found.",
            )
            answer = (
                f"{search_status} I can't provide a current answer without web sources. "
                "Please try again later."
            )
        else:
            try:
                answer = await answer_general_question(
                    request.app.state.model,
                    payload.question,
                    messages,
                    web_sources,
                )
            except Exception as model_error:
                summaries = [
                    f"- [{source['source']}]({source['url']}): {source['content']}"
                    if source.get("url")
                    else f"- [{source['source']}]: {source['content']}"
                    for source in web_sources[:5]
                ]
                answer = (
                    "I found recent web sources, but the model could not format a final "
                    "answer reliably. Review the matching sources below:\n\n"
                    + "\n".join(summaries)
                )
        messages.append(
            {"role": "assistant", "content": answer, "sources": web_sources}
        )
        await save_thread(
            settings,
            thread_id,
            payload.question,
            answer,
            messages,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail=f"General chat service error: {exc}",
        ) from exc
    return ChatResponse(
        thread_id=thread_id,
        answer=answer,
        sources=[SourceDocument(**source) for source in web_sources],
        trace=[],
    )


@router.get("/threads/{thread_id}", response_model=ThreadResponse)
async def get_thread(thread_id: str) -> ThreadResponse:
    thread = await get_saved_thread(get_settings(), thread_id)
    if thread is None:
        raise HTTPException(status_code=404, detail="No saved conversation exists for this thread.")
    return ThreadResponse(
        thread_id=thread_id,
        question=thread["question"],
        answer=thread["answer"],
        messages=thread["messages"],
    )
