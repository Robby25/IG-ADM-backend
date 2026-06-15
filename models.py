"""Pydantic models for request/response schemas."""
from typing import Optional, List, Literal
from pydantic import BaseModel, Field, field_validator


SUPPORTED_LANGUAGES = {"en", "es", "fr", "de", "it", "pt", "hi", "ja", "zh"}

MIN_PROMPT_LENGTH_FOR_CLARIFICATION = 5


class PromptRequest(BaseModel):
    prompt: str = Field(..., description="User's query")
    targetLanguage: str = Field(..., description="ISO language code")
    contextId: Optional[str] = Field(default=None, description="UUID for conversation tracking")
    page: int = Field(default=1, ge=1, description="Page number for pagination")
    pageSize: int = Field(default=10, ge=1, le=100, description="Items per page")

    @field_validator("prompt")
    @classmethod
    def prompt_must_not_be_blank(cls, v: str) -> str:
        if v is None or v.strip() == "":
            raise ValueError("prompt must not be empty")
        return v

    @field_validator("targetLanguage")
    @classmethod
    def language_must_not_be_blank(cls, v: str) -> str:
        if v is None or v.strip() == "":
            raise ValueError("targetLanguage must not be empty")
        return v


class ErrorResponse(BaseModel):
    error: str
    message: str


class ClarificationResponse(BaseModel):
    status: Literal["NEEDS_CLARIFICATION"] = "NEEDS_CLARIFICATION"
    message: str


class InsightItem(BaseModel):
    id: str
    title: str
    content: str
    category: str
    language: str
    createdAt: str


class PaginationMeta(BaseModel):
    page: int
    pageSize: int
    totalItems: int
    totalPages: int
    hasNextPage: bool
    hasPreviousPage: bool


class SuccessResponse(BaseModel):
    status: Literal["SUCCESS"] = "SUCCESS"
    contextId: str
    data: List[InsightItem]
    pagination: PaginationMeta
