# Architecture

## Research request

`POST /api/chat` runs a LangGraph `StateGraph` research workflow:

1. **Supervisor** turns the request into a focused retrieval query.
2. **Knowledge** retrieves relevant ChromaDB passages.
3. **Researcher** optionally searches DuckDuckGo when web research is enabled in the request. Provider failures are reported in the trace and do not prevent analysis from continuing without web results.
4. **Analyst** combines conversation context, retrieved evidence, and optional calculator output.
5. **Verifier** checks the draft against the evidence before returning it.

The assistant stores each thread's messages in PostgreSQL. Reuse a thread ID to continue the same conversation.

## LangChain and LangGraph roles

- **LangChain** provides chat model providers and fallback routing, prompt templates, runnable chains, text splitting, embeddings, and ChromaDB integration.
- **LangGraph** provides the stateful research workflow, graph nodes, conditional web-search routing, and execution until the verifier completes.
- The graph nodes call LangChain prompts and LangChain-compatible chat models. This keeps model-provider integrations and RAG utilities separate from workflow orchestration.

## Knowledge ingestion

The documents API accepts pasted text or `.txt`, `.md`, and text-based `.pdf` uploads. The ingestion pipeline splits content into overlapping chunks and stores each chunk with a document ID and source label in ChromaDB. Embeddings use a lightweight deterministic hash representation so the backend can run in small hosted environments without downloading a large PyTorch model.

## Local services and privacy

PostgreSQL runs in Docker Compose for local development. ChromaDB and downloaded embedding model files are stored locally. The chat model starts with the provider selected through `AI_PROVIDER` and falls back to other providers with configured credentials when a request fails. This may send prompts and retrieved content to those providers, so only configure services approved for that data. Web search is opt-in per chat request; when enabled, the query is sent to DuckDuckGo. Uploaded content is only used for local retrieval and model prompts.

## Evaluation

`evaluation/dataset.json` defines document-grounded test cases. `evaluation/evaluate.py` adds case documents to the running API, checks answer terms and evidence citations, and removes the temporary documents afterward.
