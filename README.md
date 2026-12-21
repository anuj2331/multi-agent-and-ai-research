# Multi-Agent AI Research & Decision Assistant

A research assistant built with React, TypeScript, Tailwind CSS, FastAPI, LangGraph, LangChain provider integrations, lightweight hosted-compatible embeddings, ChromaDB, and PostgreSQL.

## What it does

- Orchestrates five agents: **Supervisor**, **Knowledge**, **Researcher**, **Analyst**, and **Verifier**.
- Uses LangGraph `StateGraph` orchestration and LangChain prompts, runnable model chains, embeddings, text splitting, and vector-store integrations.
- Retrieves evidence from locally stored documents using ChromaDB and a Hugging Face sentence-transformer model.
- Optionally searches the web when **Include web research** is enabled. The search library automatically selects a working provider; if web lookup is unavailable, the research assistant continues without web results and reports the issue in the workflow.
- Includes a separate **General chat** section that searches the web for each question and returns clickable evidence links without using local documents. If web search fails or returns no results, it reports that current information could not be verified instead of answering from model-only knowledge.
- Uses a restricted arithmetic calculator for explicit calculations.
- Saves conversation messages and agent activity in PostgreSQL.
- Accepts pasted notes and `.txt`, `.md`, or text-based `.pdf` documents.

The research assistant does not search the web unless the user opts in. General chat searches the web automatically and includes matching links when results are available; without web results, it does not provide an unsourced answer.

## Project layout

```text
frontend/
  src/components/   ChatWindow, MessageBubble, AgentTrace
  src/pages/        Chat, Documents
  src/services/     typed API client
backend/
  app/api/          chat, documents, health routes
  app/agents/       supervisor, knowledge, researcher, analyst, verifier
  app/research/     LangGraph assistant orchestration and state
  app/tools/        web search, safe calculator
  app/retrieval/    embeddings, vector store, retriever
  app/ingestion/    loaders, chunking, ingestion pipeline
  app/database/     PostgreSQL account and conversation storage
  app/schemas/      request and response models
  tests/
evaluation/
docs/
docker-compose.yml
```

## Requirements

- Python 3.11 or newer
- Node.js 20 or newer
- Docker Desktop with Docker Compose, or a local PostgreSQL installation
- API credentials for the provider selected by `AI_PROVIDER`

## Local accounts

The app has a built-in local demo account flow; no external identity provider is needed. Register
with a username, email, password (at least 8 characters), and a PNG, JPEG, WEBP, or GIF profile
image (up to 5 MB). Sign in with email and password. Passwords are stored as PBKDF2 hashes, and
sessions expire after seven days. User and session tables are created automatically in PostgreSQL.

This basic account system is intended for local demos, not production use. It does not include
email verification, password recovery, or abuse prevention. Chat, documents, and research thread data
remain shared across users; they are not partitioned by account.

## Run locally on Windows

1. Copy `.env.example` to `.env` in the project root. Set `AI_PROVIDER` and the matching API key.
2. Start PostgreSQL. Use Docker Compose if Docker is installed:

   ```powershell
   docker compose up -d
   ```

   If you are using an installed Windows PostgreSQL service instead, make sure that service is running and follow [Windows PostgreSQL setup](#windows-postgresql-setup) below.

3. In a terminal, install and start the API:

   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   uvicorn app.main:app --reload
   ```

   The API uses lightweight deterministic embeddings, so hosted deployments do not need a Hugging Face model download. The API is at <http://localhost:8000>; interactive API docs are at <http://localhost:8000/docs>.

4. In another terminal, install and start the frontend:

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

   Open <http://localhost:5173>.

If you already run PostgreSQL locally, set `DATABASE_URL` in `.env`. Set `AI_PROVIDER` to `groq`, `cohere`, or `azure`, and configure the matching provider variables. Groq is the default, with Cohere available as a fallback when both credentials are configured.

### PostgreSQL password authentication failed

The default connection is `research` / `research` on `localhost:5432`. A PostgreSQL server is responding, but it does not accept that password. Choose the fix that matches the server you intended to use:

- **Docker Compose PostgreSQL:** if this database uses an existing Compose volume, changing `POSTGRES_PASSWORD` in the Compose file does not reset the password stored in that volume. From the project root, reset the role from inside the container:

  ```powershell
  docker compose exec -u postgres postgres psql -d postgres -c "ALTER ROLE research WITH PASSWORD 'research';"
  ```

  Then restart the API. This changes the PostgreSQL role password; it does not delete database data.

- **Windows PostgreSQL service:** see the step-by-step instructions below. They reset/create the application's local role and database without deleting existing data.

The API reads `.env` from the project root (the same directory as `docker-compose.yml`), not from `backend`. Restart Uvicorn after changing the file.

### Windows PostgreSQL setup

The following is for the local PostgreSQL Windows service, not Docker. Open PowerShell and connect as your PostgreSQL administrator (usually `postgres`):

```powershell
& "C:\Program Files\PostgreSQL\18\bin\psql.exe" -h localhost -p 5432 -U postgres -d postgres
```

Enter the `postgres` administrator password when prompted. At the `postgres=#` prompt, set the application role password:

```sql
ALTER ROLE research WITH LOGIN PASSWORD 'research';
```

If PostgreSQL reports that the role does not exist, create it instead:

```sql
CREATE ROLE research WITH LOGIN PASSWORD 'research';
```

Check whether the database exists:

```text
\l research
```

If it is not listed, create it:

```sql
CREATE DATABASE research OWNER research;
```

Exit `psql`:

```text
\q
```

In the project-root `.env`, set the matching connection string:

```text
DATABASE_URL=postgresql://<database-user>:<database-password>@<database-host>:5432/<database-name>
```

Then restart the backend. If you prefer a different password, set that same password in both the SQL command and `DATABASE_URL`. URL-encode special characters in the password.

If the `psql` command reports that the file cannot be found, replace `18` in the path with the PostgreSQL version installed on your machine.

## Use the application

1. Open **Knowledge base** and paste research notes or upload a `.txt`, `.md`, or text-based `.pdf` file.
2. Start a chat and ask a question grounded in your knowledge base.
3. Optionally enable **Include web research**. Web queries go to DuckDuckGo; this is the only feature that sends a query outside your machine.
4. Expand **Agent activity** and **Evidence used** to inspect the workflow and sources.
5. Use **New research** to start a separate thread. Returning to the same thread in the same browser restores its saved conversation.

Documents are chunked into overlapping passages and stored in `backend/data/chroma`. PostgreSQL stores research threads and local demo accounts in the `postgres_data` Compose volume. The chat model is selected from the AI provider configuration in `.env`.

## API

- `GET /api/health` — API health and configured model
- `POST /api/auth/register` — create a local account with username, email, password, and profile image
- `POST /api/auth/login` — sign in with email and password
- `GET /api/auth/me` — get the signed-in account profile
- `POST /api/auth/logout` — revoke the current session
- `POST /api/chat` — run the multi-agent workflow
- `POST /api/general-chat` — web-search-backed chat without local document retrieval
- `GET /api/threads/{thread_id}` — retrieve saved conversation messages
- `GET /api/documents` — list indexed documents
- `POST /api/documents` — add pasted text
- `POST /api/documents/upload` — upload a `.txt`, `.md`, or `.pdf` file (10 MB maximum)
- `DELETE /api/documents/{document_id}` — remove a document and its chunks

Example chat request:

```json
{
  "question": "Compare the options in my research notes.",
  "thread_id": "optional-existing-thread-id",
  "enable_web_search": false
}
```

Chat responses include the answer, source passages, and a per-run agent trace. Reuse a thread ID to continue its saved conversation.

## Evaluation and tests

Start the API and its services, then from the repository root run:

```powershell
backend\.venv\Scripts\python.exe evaluation\evaluate.py
```

The evaluator adds temporary documents, checks answer-term coverage and evidence, then deletes the test documents.

Run backend tests:

```powershell
cd backend
python -m pytest
```

Build and type-check the frontend:

```powershell
cd frontend
npm run build
```

## GitHub, Render, and Vercel deployment

The repository includes `render.yaml` and `frontend/vercel.json`. The local `.env` file is ignored and must not be committed.

### Render backend

1. Create a Render PostgreSQL database or use an external PostgreSQL provider.
2. Create a Blueprint from `render.yaml`, or create a Python web service with:
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
3. Set these Render environment variables:
   - `DATABASE_URL`
   - `AI_PROVIDER`
   - `GROQ_API_KEY`, `GROQ_MODEL`, or the credentials for Cohere/Azure
   - `CORS_ORIGINS=https://your-vercel-domain.vercel.app`
   - `CHROMA_PERSIST_DIRECTORY=/tmp/data/chroma`
4. Use `/api/health` as the health-check URL.

ChromaDB is local to the Render instance. `/tmp` storage is not durable across restarts or redeploys. For durable uploaded documents, mount persistent storage or use an external vector database.

### Vercel frontend

1. Import the repository in Vercel.
2. Set the frontend root directory to `frontend`.
3. Set `VITE_API_URL` to the Render backend origin, for example:

   ```text
   VITE_API_URL=https://fieldnotes-backend.onrender.com
   ```

   Do not append `/api`; the frontend adds it automatically.
4. Deploy. Update `CORS_ORIGINS` on Render if the Vercel domain changes.

## Configuration

`AI_PROVIDER` is the preferred provider. If a model request fails, the API tries other configured providers (Groq, Cohere, and Azure OpenAI) in turn. Prompts may be sent to those providers, so only configure credentials for services approved for your data. See `.env.example` for provider credentials and model names, plus the database URL, embedding model, ChromaDB location, upload size, web-search result limit, CORS origin, and frontend API URL.
