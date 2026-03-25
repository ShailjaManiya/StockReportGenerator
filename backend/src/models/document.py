"""
Document models for RAG system
"""
from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from enum import Enum


class DocumentSourceType(str, Enum):
    """Document source types"""
    FILE = "file"
    URL = "url"


class DocumentStatus(str, Enum):
    """Document processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    CHUNKING = "chunking"
    EMBEDDING = "embedding"
    STORING = "storing"
    COMPLETED = "completed"
    FAILED = "failed"


class DocumentCreate(BaseModel):
    """Document creation model"""
    source_type: DocumentSourceType
    source: str  # File path or URL
    title: Optional[str] = None
    description: Optional[str] = None
    metadata: Optional[dict] = None


class DocumentChunk(BaseModel):
    """Document chunk model"""
    chunk_id: str
    document_id: str
    content: str
    chunk_index: int
    start_char: Optional[int] = None
    end_char: Optional[int] = None
    metadata: Optional[dict] = None


class DocumentResponse(BaseModel):
    """Document response model"""
    id: str
    source_type: DocumentSourceType
    source: str
    title: Optional[str] = None
    description: Optional[str] = None
    status: DocumentStatus
    total_chunks: int = 0
    processed_chunks: int = 0
    retry_count: int = 0
    created_at: datetime
    updated_at: datetime
    metadata: Optional[dict] = None
    error: Optional[str] = None


class DocumentInDB(BaseModel):
    """Document in database model"""
    id: Optional[str] = None
    source_type: DocumentSourceType
    source: str
    title: Optional[str] = None
    description: Optional[str] = None
    status: DocumentStatus = DocumentStatus.PENDING
    total_chunks: int = 0
    processed_chunks: int = 0
    retry_count: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    metadata: Optional[dict] = None
    error: Optional[str] = None

    model_config = {"populate_by_name": True}


class BatchDocumentCreate(BaseModel):
    """Batch document creation model"""
    documents: List[DocumentCreate]


class ProcessingStatus(BaseModel):
    """WebSocket status update model"""
    document_id: str
    status: DocumentStatus
    progress: float = 0.0  # 0.0 to 1.0
    message: str = ""
    total_chunks: int = 0
    processed_chunks: int = 0
    error: Optional[str] = None

