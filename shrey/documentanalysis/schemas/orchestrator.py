"""
Inscriptor — Orchestrator Integration Schemas

Pydantic models for the V1 integration contract between the Orchestrator
and the Document Analysis Agent.
"""

from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field


class DocumentPayload(BaseModel):
    """Payload representing the document to be analyzed."""

    url: Optional[str] = Field(
        default=None,
        description="URL of the document to download and analyze.",
    )
    file_type: Optional[str] = Field(
        default=None,
        description="File extension/type (e.g., 'pdf', 'png').",
    )


class OrchestratorRequest(BaseModel):
    """V1 Request payload from the Orchestrator."""

    request_id: str = Field(..., description="Unique identifier for this specific request.")
    session_id: str = Field(..., description="Unique identifier for the conversation session.")
    task: str = Field(default="document_analysis", description="The specific task to perform.")
    user_query: Optional[str] = Field(default=None, description="The query from the user, if any.")
    document: DocumentPayload = Field(..., description="Document metadata and URL.")
    context: dict[str, Any] = Field(default_factory=dict, description="Additional orchestrator context.")


class OrchestratorError(BaseModel):
    """Structured error response for the Orchestrator."""

    code: str = Field(..., description="Error code (e.g., DOCUMENT_NOT_FOUND, INTERNAL_ERROR).")
    message: str = Field(..., description="Human-readable error message.")
    details: Optional[dict[str, Any]] = Field(default=None, description="Additional error context.")


class OrchestratorResponse(BaseModel):
    """V1 Response envelope for the Orchestrator."""

    status: str = Field(..., description="'success' or 'error'")
    agent: str = Field(default="document_intelligence", description="The agent that processed the request.")
    request_id: str = Field(..., description="The request_id from the incoming request.")
    execution_time: float = Field(..., description="Total execution time in seconds.")
    payload: Optional[Any] = Field(
        default=None, description="The agent's specific extraction payload on success."
    )
    error: Optional[OrchestratorError] = Field(
        default=None, description="Error details if status is 'error'."
    )
