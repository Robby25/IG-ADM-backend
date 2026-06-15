"""
Middleware (BFF) API service.

Sits between a frontend client and an AI/LLM service.
Validates requests, decides whether an "AI call" should be made (simulated here
with dummy data), and returns structured responses including pagination.
"""
import uuid

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from models import (
    PromptRequest,
    SUPPORTED_LANGUAGES,
    MIN_PROMPT_LENGTH_FOR_CLARIFICATION,
)
from data_store import get_or_create_insights, paginate


app = FastAPI(title="AI Middleware BFF", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def error_response(status_code: int, error: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "message": message},
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Catch malformed/missing-field requests and return structured 4xx errors."""
    errors = exc.errors()
    # Try to find a useful field name for the message
    field = errors[0]["loc"][-1] if errors else "request"
    return error_response(
        status.HTTP_400_BAD_REQUEST,
        "VALIDATION_ERROR",
        f"Invalid request: '{field}' is missing or invalid.",
    )


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/api/prompt")
async def submit_prompt(payload: PromptRequest):
    prompt = payload.prompt.strip()
    target_language = payload.targetLanguage.strip().lower()

    # --- Validation: prompt presence (also enforced by pydantic, double-checked here) ---
    if not prompt:
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_PROMPT",
            "Prompt is required and must not be empty.",
        )

    # --- Validation: supported target language ---
    if target_language not in SUPPORTED_LANGUAGES:
        return error_response(
            status.HTTP_400_BAD_REQUEST,
            "INVALID_LANGUAGE",
            f"Target language '{payload.targetLanguage}' is not supported. "
            f"Supported languages: {', '.join(sorted(SUPPORTED_LANGUAGES))}.",
        )

    # --- Validation: contextId format if provided ---
    context_id = payload.contextId
    if context_id:
        try:
            uuid.UUID(context_id)
        except ValueError:
            return error_response(
                status.HTTP_400_BAD_REQUEST,
                "INVALID_CONTEXT_ID",
                "contextId must be a valid UUID.",
            )
    else:
        context_id = str(uuid.uuid4())

    # --- Clarification check: short / low-context prompts skip the AI call ---
    if len(prompt) < MIN_PROMPT_LENGTH_FOR_CLARIFICATION:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "NEEDS_CLARIFICATION",
                "message": (
                    "Please provide more details. Your prompt is too short for "
                    "the AI service to generate meaningful insights."
                ),
            },
        )

    # --- Simulated AI call (dummy data) ---
    all_insights = get_or_create_insights(context_id, prompt, target_language)
    page_items, pagination_meta = paginate(all_insights, payload.page, payload.pageSize)

    return JSONResponse(
        status_code=status.HTTP_200_OK,
        content={
            "status": "SUCCESS",
            "contextId": context_id,
            "data": [item.model_dump() for item in page_items],
            "pagination": pagination_meta,
        },
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
