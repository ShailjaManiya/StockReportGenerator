"""
Document feeder routes for RAG system
Handles document upload, URL processing, and WebSocket status
"""
from fastapi import APIRouter, HTTPException, status, UploadFile, File, Form, WebSocket, WebSocketDisconnect, Request
from typing import Optional, List, Dict, Callable
import uuid
import json
import logging
from pathlib import Path
from datetime import datetime

from models.document import (
    DocumentCreate,
    DocumentResponse,
    DocumentInDB,
    DocumentSourceType,
    DocumentStatus,
    ProcessingStatus,
    BatchDocumentCreate
)
from server import get_database
from services.task_manager import get_task_manager
from services.document_processor import get_document_processor
from utils.rate_limiter import get_upload_rate_limit, get_default_rate_limit

logger = logging.getLogger(__name__)
data_feeder_router = APIRouter()

# Upload directory
UPLOAD_DIR = Path("./uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@data_feeder_router.post("/upload-document", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
@get_upload_rate_limit()
async def upload_document(
    request: Request,
    file: UploadFile = File(...),
    title: Optional[str] = Form(None),
    description: Optional[str] = Form(None),
):
    """
    Upload a document file for processing
    
    Supports: PDF, TXT, MD, DOC, DOCX, HTML
    """
    try:
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Save uploaded file
        file_extension = Path(file.filename).suffix
        file_path = UPLOAD_DIR / f"{document_id}{file_extension}"
        
        # Write file
        content = await file.read()
        with open(file_path, "wb") as f:
            f.write(content)
        
        # Create document record
        db = get_database()
        document = DocumentInDB(
            id=document_id,
            source_type=DocumentSourceType.FILE,
            source=str(file_path),
            title=title or file.filename,
            description=description,
            status=DocumentStatus.PENDING,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Save to database
        await db.documents.insert_one(document.model_dump(by_alias=True, exclude_none=True))
        
        # Start background processing
        task_manager = get_task_manager()
        task_manager.start_processing(
            document_id=document_id,
            source_type=DocumentSourceType.FILE,
            source=str(file_path),
            metadata={
                "filename": file.filename,
                "content_type": file.content_type,
                "title": title,
                "description": description
            }
        )
        
        return DocumentResponse(
            id=document_id,
            source_type=DocumentSourceType.FILE,
            source=str(file_path),
            title=title or file.filename,
            description=description,
            status=DocumentStatus.PENDING,
            retry_count=0,
            created_at=document.created_at,
            updated_at=document.updated_at
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error uploading document: {str(e)}"
        )


@data_feeder_router.post("/process-url", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED)
@get_upload_rate_limit()
async def process_url(
    request: Request,
    document_data: DocumentCreate
):
    """
    Process a document from URL
    
    The source field should contain the URL to process
    """
    if document_data.source_type != DocumentSourceType.URL:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="source_type must be 'url' for this endpoint"
        )
    
    try:
        # Generate document ID
        document_id = str(uuid.uuid4())
        
        # Create document record
        db = get_database()
        document = DocumentInDB(
            id=document_id,
            source_type=DocumentSourceType.URL,
            source=document_data.source,
            title=document_data.title,
            description=document_data.description,
            status=DocumentStatus.PENDING,
            metadata=document_data.metadata,
            created_at=datetime.utcnow(),
            updated_at=datetime.utcnow()
        )
        
        # Save to database
        await db.documents.insert_one(document.model_dump(by_alias=True, exclude_none=True))
        
        # Start background processing
        task_manager = get_task_manager()
        task_manager.start_processing(
            document_id=document_id,
            source_type=DocumentSourceType.URL,
            source=document_data.source,
            metadata={
                "title": document_data.title,
                "description": document_data.description,
                **(document_data.metadata or {})
            }
        )
        
        return DocumentResponse(
            id=document_id,
            source_type=DocumentSourceType.URL,
            source=document_data.source,
            title=document_data.title,
            description=document_data.description,
            status=DocumentStatus.PENDING,
            retry_count=0,
            metadata=document_data.metadata,
            created_at=document.created_at,
            updated_at=document.updated_at
        )
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error processing URL: {str(e)}"
        )


@data_feeder_router.get("/document/{document_id}", response_model=DocumentResponse)
@get_default_rate_limit()
async def get_document(request: Request, document_id: str):
    """Get document status and information"""
    db = get_database()
    document = await db.documents.find_one({"id": document_id})
    
    if not document:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found"
        )
    
    return DocumentResponse(
        id=document["id"],
        source_type=DocumentSourceType(document["source_type"]),
        source=document["source"],
        title=document.get("title"),
        description=document.get("description"),
        status=DocumentStatus(document["status"]),
        total_chunks=document.get("total_chunks", 0),
        processed_chunks=document.get("processed_chunks", 0),
        retry_count=document.get("retry_count", 0),
        created_at=document["created_at"],
        updated_at=document["updated_at"],
        metadata=document.get("metadata"),
        error=document.get("error")
    )


@data_feeder_router.get("/documents", response_model=list[DocumentResponse])
@get_default_rate_limit()
async def list_documents(request: Request, skip: int = 0, limit: int = 50):
    """List all documents"""
    db = get_database()
    cursor = db.documents.find().skip(skip).limit(limit).sort("created_at", -1)
    documents = await cursor.to_list(length=limit)
    
    return [
        DocumentResponse(
            id=doc["id"],
            source_type=DocumentSourceType(doc["source_type"]),
            source=doc["source"],
            title=doc.get("title"),
            description=doc.get("description"),
            status=DocumentStatus(doc["status"]),
            total_chunks=doc.get("total_chunks", 0),
            processed_chunks=doc.get("processed_chunks", 0),
            retry_count=doc.get("retry_count", 0),
            created_at=doc["created_at"],
            updated_at=doc["updated_at"],
            metadata=doc.get("metadata"),
            error=doc.get("error")
        )
        for doc in documents
    ]


@data_feeder_router.post("/batch-upload-documents", response_model=List[DocumentResponse], status_code=status.HTTP_201_CREATED)
@get_upload_rate_limit()
async def batch_upload_documents(
    request: Request,
    files: List[UploadFile] = File(...),
):
    """
    Upload multiple document files for processing
    
    Supports: PDF, TXT, MD, DOC, DOCX, HTML
    Processes files in background without blocking
    """
    try:
        db = get_database()
        task_manager = get_task_manager()
        documents_created = []
        
        # Process each file
        for file in files:
            try:
                # Generate document ID
                document_id = str(uuid.uuid4())
                
                # Save uploaded file
                file_extension = Path(file.filename).suffix
                file_path = UPLOAD_DIR / f"{document_id}{file_extension}"
                
                # Write file
                content = await file.read()
                with open(file_path, "wb") as f:
                    f.write(content)
                
                # Create document record
                document = DocumentInDB(
                    id=document_id,
                    source_type=DocumentSourceType.FILE,
                    source=str(file_path),
                    title=file.filename,
                    status=DocumentStatus.PENDING,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                
                # Save to database
                await db.documents.insert_one(document.model_dump(by_alias=True, exclude_none=True))
                
                # Queue for background processing (non-blocking)
                task_manager.start_processing(
                    document_id=document_id,
                    source_type=DocumentSourceType.FILE,
                    source=str(file_path),
                    metadata={
                        "filename": file.filename,
                        "content_type": file.content_type
                    }
                )
                
                documents_created.append(DocumentResponse(
                    id=document_id,
                    source_type=DocumentSourceType.FILE,
                    source=str(file_path),
                    title=file.filename,
                    status=DocumentStatus.PENDING,
                    retry_count=0,
                    created_at=document.created_at,
                    updated_at=document.updated_at
                ))
                
            except Exception as e:
                logger.error(f"Error processing file {file.filename}: {e}")
                # Continue with other files
                continue
        
        logger.info(f"Batch upload: {len(documents_created)} documents queued for processing")
        return documents_created
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error in batch upload: {str(e)}"
        )


@data_feeder_router.post("/batch-process-urls", response_model=List[DocumentResponse], status_code=status.HTTP_201_CREATED)
@get_upload_rate_limit()
async def batch_process_urls(
    request: Request,
    batch_data: BatchDocumentCreate
):
    """
    Process multiple documents from URLs
    
    Processes URLs in background without blocking
    """
    try:
        db = get_database()
        task_manager = get_task_manager()
        documents_created = []
        
        # Process each document
        for doc_data in batch_data.documents:
            if doc_data.source_type != DocumentSourceType.URL:
                logger.warning(f"Skipping non-URL document: {doc_data.source_type}")
                continue
            
            try:
                # Generate document ID
                document_id = str(uuid.uuid4())
                
                # Create document record
                document = DocumentInDB(
                    id=document_id,
                    source_type=DocumentSourceType.URL,
                    source=doc_data.source,
                    title=doc_data.title,
                    description=doc_data.description,
                    status=DocumentStatus.PENDING,
                    metadata=doc_data.metadata,
                    created_at=datetime.utcnow(),
                    updated_at=datetime.utcnow()
                )
                
                # Save to database
                await db.documents.insert_one(document.model_dump(by_alias=True, exclude_none=True))
                
                # Queue for background processing (non-blocking)
                task_manager.start_processing(
                    document_id=document_id,
                    source_type=DocumentSourceType.URL,
                    source=doc_data.source,
                    metadata={
                        "title": doc_data.title,
                        "description": doc_data.description,
                        **(doc_data.metadata or {})
                    }
                )
                
                documents_created.append(DocumentResponse(
                    id=document_id,
                    source_type=DocumentSourceType.URL,
                    source=doc_data.source,
                    title=doc_data.title,
                    description=doc_data.description,
                    status=DocumentStatus.PENDING,
                    retry_count=0,
                    metadata=doc_data.metadata,
                    created_at=document.created_at,
                    updated_at=document.updated_at
                ))
                
            except Exception as e:
                logger.error(f"Error processing URL {doc_data.source}: {e}")
                # Continue with other URLs
                continue
        
        logger.info(f"Batch URL processing: {len(documents_created)} documents queued for processing")
        return documents_created
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error in batch URL processing: {str(e)}"
        )


@data_feeder_router.websocket("/ws/status")
async def websocket_status(websocket: WebSocket):
    """
    WebSocket endpoint for real-time document processing status (single connection for all documents)
    
    Connect to: ws://localhost:8000/api/v1/data-feeder/ws/status
    
    Message format:
    - Subscribe: {"action": "subscribe", "document_ids": ["id1", "id2", ...]}
    - Unsubscribe: {"action": "unsubscribe", "document_ids": ["id1", "id2", ...]}
    - Ping: "ping" (returns "pong")
    """
    await websocket.accept()
    
    task_manager = get_task_manager()
    subscribed_documents: set = set()
    callbacks: Dict[str, Callable] = {}
    
    async def status_callback(document_id: str, status_update: ProcessingStatus):
        """Send status update via WebSocket if document is subscribed"""
        if document_id in subscribed_documents:
            try:
                await websocket.send_json(status_update.model_dump())
            except Exception as e:
                logger.error(f"Error sending WebSocket message for {document_id}: {e}")
    
    try:
        # Keep connection alive and listen for messages
        while True:
            try:
                data = await websocket.receive_text()
                
                # Handle ping/pong
                if data == "ping":
                    await websocket.send_text("pong")
                    continue
                
                # Parse JSON message
                try:
                    message = json.loads(data)
                    action = message.get("action")
                    
                    if action == "subscribe":
                        # Subscribe to document(s)
                        document_ids = message.get("document_ids", [])
                        if not isinstance(document_ids, list):
                            document_ids = [document_ids]
                        
                        db = get_database()
                        for doc_id in document_ids:
                            if doc_id not in subscribed_documents:
                                subscribed_documents.add(doc_id)
                                
                                # Register callback for this document (use closure to capture doc_id properly)
                                def make_callback(captured_doc_id: str):
                                    async def callback(status_update: ProcessingStatus):
                                        await status_callback(captured_doc_id, status_update)
                                    return callback
                                
                                callback_func = make_callback(doc_id)
                                callbacks[doc_id] = callback_func
                                task_manager.register_status_callback(doc_id, callback_func)
                                
                                # Send initial status
                                document = await db.documents.find_one({"id": doc_id})
                                if document:
                                    initial_status = ProcessingStatus(
                                        document_id=doc_id,
                                        status=DocumentStatus(document["status"]),
                                        progress=document.get("processed_chunks", 0) / max(document.get("total_chunks", 1), 1),
                                        message=f"Status: {document['status']}",
                                        total_chunks=document.get("total_chunks", 0),
                                        processed_chunks=document.get("processed_chunks", 0)
                                    )
                                    await websocket.send_json(initial_status.model_dump())
                        
                        logger.info(f"Subscribed to {len(document_ids)} document(s) via WebSocket")
                    
                    elif action == "unsubscribe":
                        # Unsubscribe from document(s)
                        document_ids = message.get("document_ids", [])
                        if not isinstance(document_ids, list):
                            document_ids = [document_ids]
                        
                        for doc_id in document_ids:
                            if doc_id in subscribed_documents:
                                subscribed_documents.remove(doc_id)
                                # Clean up callback
                                if doc_id in callbacks:
                                    if doc_id in task_manager.status_callbacks:
                                        del task_manager.status_callbacks[doc_id]
                                    del callbacks[doc_id]
                        
                        logger.info(f"Unsubscribed from {len(document_ids)} document(s) via WebSocket")
                    
                except json.JSONDecodeError:
                    logger.warning(f"Invalid JSON message received: {data}")
                    
            except WebSocketDisconnect:
                break
                
    except WebSocketDisconnect:
        logger.info("WebSocket disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        await websocket.close()
    finally:
        # Clean up all callbacks
        for doc_id in list(subscribed_documents):
            if doc_id in task_manager.status_callbacks:
                del task_manager.status_callbacks[doc_id]
        subscribed_documents.clear()
        callbacks.clear()
