from langchain_chroma import Chroma


async def retrieve_documents(
    vector_store: Chroma,
    query: str,
    fallback_query: str | None = None,
    limit: int = 10,
) -> list[dict[str, str]]:
    queries = [query]
    if fallback_query and fallback_query.strip() != query.strip():
        queries.append(fallback_query.strip())

    per_query_limit = max(4, limit // len(queries))
    found: dict[str, dict[str, str]] = {}
    for search_query in queries:
        documents = await vector_store.asimilarity_search(
            search_query,
            k=per_query_limit,
        )
        for document in documents:
            content = document.page_content.strip()
            if content and content not in found:
                found[content] = {
                    "source": str(document.metadata.get("source", "Unknown source")),
                    "content": content,
                    "kind": "document",
                    "url": "",
                }

    return list(found.values())[:limit]
