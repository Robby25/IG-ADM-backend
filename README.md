# AI Insights Middleware — Backend (BFF)

A FastAPI middleware service that sits between a frontend client and an AI/LLM
service. It validates incoming prompts, decides whether a downstream "AI call"
should be made, and returns structured responses — including pagination.

No real LLM is called; insights are generated from an in-memory dummy data
store, keyed by `contextId`.

## Tech Stack

- **FastAPI** — web framework, routing, request/response handling
- **Pydantic v2** — schema validation for request bodies
- **Uvicorn** — ASGI server

## Getting Started

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

Server runs at `http://localhost:8000`. Interactive API docs (Swagger UI) are
available at `http://localhost:8000/docs`.

## API Reference

### `GET /health`

Simple health check.

```json
{ "status": "ok" }
```

### `POST /api/prompt`

Submits a prompt for processing.

**Request body:**

| Field          | Type          | Required | Notes                                  |
|----------------|---------------|----------|------------------------------------------|
| `prompt`       | string        | yes      | User's query                            |
| `targetLanguage` | string      | yes      | ISO code — one of `en, es, fr, de, it, pt, hi, ja, zh` |
| `contextId`    | string (UUID) | no       | Reuse to continue an existing conversation / fetch further pages |
| `page`         | integer       | no       | Default `1`                             |
| `pageSize`     | integer       | no       | Default `10`, max `100`                 |

**Responses**

1. **Validation error — `400`**

   Triggered when `prompt` is missing/empty, `targetLanguage` is unsupported,
   or `contextId` is not a valid UUID. Also covers malformed request bodies
   (wrong types, missing required fields).

   ```json
   { "error": "INVALID_LANGUAGE", "message": "Target language 'xx' is not supported. ..." }
   ```

   Possible `error` codes: `VALIDATION_ERROR`, `INVALID_PROMPT`,
   `INVALID_LANGUAGE`, `INVALID_CONTEXT_ID`.

2. **Needs clarification — `200`**

   Returned when the prompt is shorter than 5 characters. **No downstream
   "AI call" is made** in this case — the check happens before any data
   generation.

   ```json
   { "status": "NEEDS_CLARIFICATION", "message": "Please provide more details. ..." }
   ```

3. **Success — `200`**

   ```json
   {
     "status": "SUCCESS",
     "contextId": "1d853b23-53a7-4b6d-801a-de93bf1975fd",
     "data": [
       {
         "id": "c99b132a-9579-4a9d-a4f4-2edb95c87b9d",
         "title": "Sentiment Insight #1 for 'hello there'",
         "content": "This is a generated sentiment insight ...",
         "category": "Sentiment",
         "language": "es",
         "createdAt": "2026-06-15T07:11:51.076908Z"
       }
     ],
     "pagination": {
       "page": 1,
       "pageSize": 10,
       "totalItems": 27,
       "totalPages": 3,
       "hasNextPage": true,
       "hasPreviousPage": false
     }
   }
   ```

   - If `contextId` is omitted, a new one is generated and a fresh dataset of
     27 dummy insights is created for it.
   - If `contextId` is provided and already known, the same dataset is reused
     (simulates caching / avoiding redundant "AI" calls) and the requested
     `page`/`pageSize` is sliced from it.

## Project Structure

```
backend/
├── main.py          # FastAPI app: routes, validation flow, exception handler
├── models.py         # Pydantic request/response schemas, supported languages
├── data_store.py      # Dummy insight generation + in-memory context cache + pagination helper
└── requirements.txt
```

## Design Notes

- **Validation happens before any "AI call"** — prompt presence, language
  support, and contextId format are all checked first. The short-prompt
  clarification check runs next, also before data generation. This mirrors a
  real AI gateway pattern: cheap checks first, expensive calls last.
- **Structured errors everywhere** — every error response follows
  `{ "error": "<CODE>", "message": "<human-readable>" }` so the frontend can
  branch on `error.error` rather than parsing strings.
- **In-memory context cache** (`_CONTEXT_STORE` in `data_store.py`) — keyed by
  `contextId`. In production this would move to Redis or a database table so
  it's shared across multiple server instances.
- **CORS is wide open** (`allow_origins=["*"]`) for local development. In a
  deployed environment this should be restricted to the known frontend
  origin(s).
