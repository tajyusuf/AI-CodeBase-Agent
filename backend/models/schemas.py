"""
schemas.py — Pydantic v2 request/response models for all API endpoints.
"""

from __future__ import annotations
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Ingestion
# ---------------------------------------------------------------------------

class IngestRequest(BaseModel):
    repo_url: Optional[str] = Field(None, description="GitHub repository URL to clone")
    local_path: Optional[str] = Field(None, description="Absolute local path to repo folder")
    branch: Optional[str] = Field("main", description="Git branch to checkout")

    model_config = {"json_schema_extra": {
        "example": {"repo_url": "https://github.com/tiangolo/fastapi"}
    }}


class IngestResponse(BaseModel):
    status: str
    message: str
    files_processed: int
    chunks_created: int
    repo_name: str
    languages: List[str]


# ---------------------------------------------------------------------------
# Chat
# ---------------------------------------------------------------------------

class ChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str


class CodeReference(BaseModel):
    file: str
    start_line: int
    end_line: int
    chunk_type: str          # function | class | module | method
    name: str
    language: str
    snippet: str             # first 10 lines of the chunk
    similarity_score: float  # cosine similarity [0, 1]


class ChatRequest(BaseModel):
    query: str
    history: List[ChatMessage] = Field(default_factory=list)
    session_id: Optional[str] = "default"

    model_config = {"json_schema_extra": {
        "example": {
            "query": "How does authentication work?",
            "history": [],
            "session_id": "demo"
        }
    }}


class ChatResponse(BaseModel):
    answer: str
    references: List[CodeReference]
    intent: str
    confidence: float        # average similarity of top references
    tokens_used: int
    session_id: str


# ---------------------------------------------------------------------------
# File listing
# ---------------------------------------------------------------------------

class FileInfo(BaseModel):
    path: str
    language: str
    size_bytes: int
    num_chunks: int


class FilesResponse(BaseModel):
    files: List[FileInfo]
    total_files: int
    total_chunks: int
    repo_name: str


# ---------------------------------------------------------------------------
# Summaries
# ---------------------------------------------------------------------------

class RepoSummaryResponse(BaseModel):
    repo_name: str
    summary: str
    total_files: int
    total_chunks: int
    languages: Dict[str, int]   # language → file count
    top_files: List[str]        # most-chunked files


class FileSummaryRequest(BaseModel):
    file_path: str


class FileSummaryResponse(BaseModel):
    file_path: str
    language: str
    summary: str
    functions: List[str]
    classes: List[str]
    num_lines: int


# ---------------------------------------------------------------------------
# Bug detection
# ---------------------------------------------------------------------------

class BugIssue(BaseModel):
    severity: str            # error | warning | info
    category: str            # unused_variable | broad_exception | magic_number | ...
    file: str
    line: int
    description: str
    suggestion: str


class BugDetectionResponse(BaseModel):
    issues: List[BugIssue]
    total: int
    files_scanned: int


# ---------------------------------------------------------------------------
# Dependency mapping
# ---------------------------------------------------------------------------

class DependencyEdge(BaseModel):
    source: str              # file that imports
    target: str              # file/module being imported
    import_name: str


class DependencyResponse(BaseModel):
    edges: List[DependencyEdge]
    nodes: List[str]
    total_edges: int


# ---------------------------------------------------------------------------
# Health / Reset
# ---------------------------------------------------------------------------

class HealthResponse(BaseModel):
    status: str
    vector_store_loaded: bool
    total_chunks: int
    repo_name: Optional[str]


class ResetResponse(BaseModel):
    status: str
    message: str
