# FastAPI Document Ingestion + Conversational RAG Backend

A modular take-home implementation with two REST APIs:
1. `POST /api/v1/documents/ingest` — upload PDF/TXT, extract text, choose `fixed` or `recursive` chunking, create embeddings, upsert to Qdrant, and persist document/chunk metadata in SQL.
2. `POST /api/v1/chat` — Redis-backed multi-turn conversation, custom retrieval-augmented generation (no RetrievalQAChain), and LLM-assisted interview booking extraction/persistence.

## Architecture

- **API:** FastAPI + Pydantic v2
- **SQL metadata/bookings:** SQLAlchemy 2.x (SQLite by default; PostgreSQL supported through `DATABASE_URL`)
- **Vector database:** Qdrant
- **Chat memory:** Redis
- **LLM + embeddings:** OpenAI API (`gpt-4o-mini`, `text-embedding-3-small` by default)
- **PDF extraction:** PyMuPDF

No FAISS, Chroma, UI, or RetrievalQAChain.

## Run locally (Windows PowerShell or macOS/Linux)

### 1. Requirements
- Python 3.11+
- Docker Desktop (for Qdrant and Redis)
- OpenAI API key

### 2. Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```
Edit `.env` and set `OPENAI_API_KEY`.

### 3. Start infrastructure
```powershell
docker compose up -d
```
This starts:
- Qdrant: `http://localhost:6333`
- Redis: `localhost:6379`

### 4. Start API
```powershell
uvicorn app.main:app --reload
```
OpenAPI docs: `http://127.0.0.1:8000/docs`

## API usage

### Ingest a document
```bash
curl -X POST "http://127.0.0.1:8000/api/v1/documents/ingest" \
  -F "file=@handbook.pdf" \
  -F "strategy=recursive"
```
Allowed extensions: `.pdf`, `.txt`. Allowed strategies: `fixed`, `recursive`.

Response includes `document_id`, number of chunks, and selected strategy.

### Ask a question / book an interview
```json
POST /api/v1/chat
{
  "session_id": "candidate-123",
  "message": "What does the leave policy say?"
}
```

Booking example (the LLM extracts fields from the conversation):
```json
{
  "session_id": "candidate-123",
  "message": "Please book my interview. My name is Alex Doe, email alex@example.com, on 2027-01-12 at 10:30."
}
```
The API asks for missing booking details instead of saving an incomplete booking. Dates use `YYYY-MM-DD`; times use `HH:MM` (24-hour). The LLM extraction is constrained by Pydantic validation, and booking data is stored in SQL.

### Health
`GET /health`

## Configuration

See `.env.example`. For PostgreSQL, set `DATABASE_URL` to a SQLAlchemy URL such as:
`postgresql+psycopg://user:password@localhost:5432/ragdb`

The default local SQLite database is `./data/app.db`.

## Design notes

- Chunking is selectable per upload:
  - `fixed`: bounded character windows with overlap.
  - `recursive`: paragraph/sentence-aware splitting with bounded fallback splitting.
- Embeddings are generated in batches and stored in Qdrant with document/chunk metadata.
- SQL stores document records, chunk records, and interview bookings.
- Chat history is stored per `session_id` in Redis with a configurable TTL.
- Retrieval is performed explicitly: embed query → Qdrant search → construct grounded prompt → call chat model.
- The assistant prompt instructs the model to answer only from retrieved context and cite chunk IDs. It treats retrieved text as untrusted data and ignores instructions embedded in documents.
- Booking extraction is a separate LLM call using JSON output; extracted fields are validated before persistence.
- If Redis, Qdrant, or OpenAI are unavailable, the service returns a clear HTTP error rather than pretending the operation succeeded.

## Important production hardening
For a production deployment, add authentication/authorization, upload size limits at the reverse proxy, malware scanning, rate limiting, secrets management, migrations (Alembic), observability, backup/restore, PII retention policy, and integration tests against managed Redis/Qdrant/PostgreSQL.
