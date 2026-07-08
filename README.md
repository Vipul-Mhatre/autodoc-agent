# autodoc-agent

An autonomous AI agent that understands natural language requests, plans a multi-step execution strategy, generates professional business documents (`.docx`), and delivers them via a FastAPI REST API.

Built for the **Python AI Engineer – Autonomous Agents** challenge.

---

## Quick Start

```bash
# 1. Clone and install
pip install -r requirements.txt

# 2. Set your Groq API key (get one free at https://console.groq.com)
set GROQ_API_KEY=gsk_your_key_here

# 3. Run
python main.py

# 4. Use it
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Create a project plan for launching a new e-commerce website"}'
```

**No API key?** The agent falls back to deterministic templates — works fully offline.

---

## API

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/agent` | Submit a natural language request |
| GET | `/download/{filename}` | Download the generated `.docx` |
| GET | `/health` | Health check + Groq connectivity |
| GET | `/` | API info + current config |

### POST /agent

**Request:**
```json
{ "request": "Create meeting minutes for the Q3 planning session" }
```

**Response:**
```json
{
  "request_id": "a1b2c3d4",
  "original_request": "...",
  "task_plan": [
    { "id": "T1", "description": "Analyze meeting request..." },
    { "id": "T2", "description": "Define meeting agenda..." }
  ],
  "execution_summary": "Processed request in 718ms. Planned 5 tasks. Executed 5 successfully.",
  "document_path": "output/document_a1b2c3d4.docx",
  "status": "success",
  "processing_time_ms": 718
}
```

---

## Architecture

```
main.py                  FastAPI app, rate limiter, routes
app/
  config.py              Pydantic Settings (env-driven config)
  guardrails.py          Request validation & content safety
  cache.py               LRU cache with TTL for LLM responses
  llm_client.py          Async Groq client (retry + fallback)
  memory.py              Per-request ConversationMemory
  agent.py               Agent orchestrator (plan → execute → generate)
  document_generator.py  python-docx renderer (markdown → Word)
```

### Agent Workflow

1. **Plan** — Classifies the request, generates a task list (via LLM or template fallback)
2. **Execute** — Runs each task with context from ConversationMemory; failed tasks auto-recover
3. **Generate** — Assembles all outputs, polishes via LLM, renders to `.docx`
4. **Return** — Response includes task plan, summary, and document path

---

## One Engineering Improvement

**ConversationMemory** (`app/memory.py`):
- Stores full execution trace (plan, task outputs, status, timestamps)
- Injects prior-task context into each subsequent LLM prompt
- Enables coherent multi-step generation (task N knows what task N-1 produced)
- Prevents cross-request leakage (fresh memory per `agent.run()`)

Without this, each task executes in isolation, producing redundant or contradictory content.

---

## Test Inputs

### Standard — Business Proposal
```json
{"request": "Create a business proposal for a mobile fitness app"}
```
→ Agent identifies "proposal", generates scope → problem → solution → resources → timeline

### Complex — Ambiguous, Multi-step
```json
{"request": "I need documentation for our team meeting last Friday about the Q3 roadmap. The engineering team wants to migrate to microservices, marketing needs a new campaign, and we have budget concerns. Also, write a proposal for the microservices migration."}
```
→ Agent detects both "meeting" and "proposal" intent, generates meeting minutes covering all three topics plus a migration proposal section

---

## Configuration

All config via environment variables or `.env` file (copy `.env.example`):

| Variable | Default | Description |
|----------|---------|-------------|
| `GROQ_API_KEY` | — | Groq API key (omit to use template fallback) |
| `GROQ_MODEL` | `mixtral-8x7b-32768` | Groq model name |
| `LOG_LEVEL` | `INFO` | Logging verbosity |
| `RATE_LIMIT_PER_MINUTE` | `20` | Max requests per IP per minute |
| `MAX_REQUEST_LENGTH` | `5000` | Max characters per request |

---

## Edge Cases Handled

| Case | Behavior |
|------|----------|
| Empty / too-short request | 400 Bad Request (guardrails) |
| Request > 5000 chars | 400 Bad Request (guardrails) |
| Toxic content (hacking, abuse) | 400 Bad Request (guardrails) |
| LLM rate-limited / down | Exponential backoff retry (3 attempts), then template fallback |
| LLM returns malformed JSON plan | Falls back to keyword-based task templates |
| Template format key mismatch | Graceful fallback without KeyError crash |
| Empty document content | Produces placeholder paragraph instead of blank page |
| Concurrent requests | Fresh ConversationMemory per request (no cross-contamination) |
| Missing Groq API key | Transparent fallback to deterministic templates |
| Document download not found | 404 with clear message |

---

## v2 Optimizations

| Area | Before | After |
|------|--------|-------|
| Latency (standard) | ~3-5s sync | **211–718ms** async |
| Duplicate requests | uncached | LRU cache hit → instant |
| Rate limiting | none | 20 req/min per IP token bucket |
| Error recovery | crash on failure | retry ×3 + graceful degradation |
| Document styling | plain | Calibri, colour headings, tables, page numbers |
| Observability | none | structured logging + timing per request |

---

## Project Structure

```
├── main.py                  # FastAPI server
├── app/
│   ├── agent.py             # Agent orchestrator
│   ├── cache.py             # LRU response cache
│   ├── config.py            # Pydantic settings
│   ├── document_generator.py# Word renderer
│   ├── guardrails.py        # Input validation
│   ├── llm_client.py        # Groq client + fallback
│   ├── memory.py            # Conversation memory
│   └── models.py            # Pydantic schemas
├── output/                  # Generated .docx files (gitignored)
├── .env.example             # Configuration template
├── .gitignore
├── requirements.txt
└── README.md
```
