"""
Background task manager for document processing
"""
import asyncio
import logging
from typing import Dict, Optional, Callable
from datetime import datetime
import uuid

from models.document import DocumentStatus, ProcessingStatus
from services.document_processor import get_document_processor
from server import get_database
from models.document import DocumentInDB, DocumentSourceType

logger = logging.getLogger(__name__)


class TaskManager:
    """Manages background document processing tasks"""
    
    def __init__(self):
        self.active_tasks: Dict[str, asyncio.Task] = {}
        self.status_callbacks: Dict[str, Callable] = {}
    
    def register_status_callback(self, document_id: str, callback: Callable):
        """Register a callback for status updates"""
        self.status_callbacks[document_id] = callback
    
    async def _status_callback(
        self,
        document_id: str,
        status: DocumentStatus,
        message: str = "",
        progress: float = 0.0,
        processed_chunks: int = 0,
        total_chunks: int = 0,
        error: Optional[str] = None
    ):
        """Internal status callback"""
        # Update database
        db = get_database()
        if db is not None:
            update_data = {
                "status": status.value,
                "updated_at": datetime.utcnow(),
                "processed_chunks": processed_chunks,
            }
            if total_chunks > 0:
                update_data["total_chunks"] = total_chunks
            if error:
                update_data["error"] = error
            # Note: retry_count is updated separately in process_document_task
            
            await db.documents.update_one(
                {"id": document_id},
                {"$set": update_data}
            )
        
        # Call registered callback (WebSocket)
        if document_id in self.status_callbacks:
            try:
                status_update = ProcessingStatus(
                    document_id=document_id,
                    status=status,
                    progress=progress,
                    message=message,
                    total_chunks=total_chunks,
                    processed_chunks=processed_chunks,
                    error=error
                )
                await self.status_callbacks[document_id](status_update)
            except Exception as e:
                logger.error(f"Error in status callback for {document_id}: {e}")
    
    async def process_document_task(
        self,
        document_id: str,
        source_type: DocumentSourceType,
        source: str,
        metadata: Optional[dict] = None,
        is_retry: bool = False
    ):
        """Background task to process a document"""
        db = get_database()
        try:
            # Update retry count if this is a retry
            if db is not None and is_retry:
                await db.documents.update_one(
                    {"id": document_id},
                    {"$inc": {"retry_count": 1}}
                )
            
            processor = get_document_processor()
            
            async def status_cb(status, message, progress=0.0, processed_chunks=0, total_chunks=0, error=None):
                await self._status_callback(
                    document_id, status, message, progress,
                    processed_chunks, total_chunks, error
                )
            
            # Process document
            num_chunks = await processor.process_document(
                source_type=source_type,
                source=source,
                document_id=document_id,
                metadata=metadata,
                status_callback=status_cb
            )
            
            logger.info(f"Document {document_id} processed successfully with {num_chunks} chunks")
            
        except Exception as e:
            logger.error(f"Error processing document {document_id}: {e}")
            
            # Get current retry count
            retry_count = 0
            if db is not None:
                doc = await db.documents.find_one({"id": document_id})
                if doc:
                    retry_count = doc.get("retry_count", 0)
            
            # Only mark as failed if retry count >= 2
            if retry_count >= 2:
                await self._status_callback(
                    document_id,
                    DocumentStatus.FAILED,
                    f"Processing failed after {retry_count} retries: {str(e)}",
                    error=str(e)
                )
            else:
                # Mark as pending for retry
                await self._status_callback(
                    document_id,
                    DocumentStatus.PENDING,
                    f"Processing failed, will retry (attempt {retry_count + 1}/2): {str(e)}",
                    error=str(e)
                )
        finally:
            # Clean up
            if document_id in self.active_tasks:
                del self.active_tasks[document_id]
            if document_id in self.status_callbacks:
                del self.status_callbacks[document_id]
    
    def start_processing(
        self,
        document_id: str,
        source_type: DocumentSourceType,
        source: str,
        metadata: Optional[dict] = None,
        is_retry: bool = False
    ):
        """Start document processing in background"""
        if document_id in self.active_tasks:
            logger.warning(f"Document {document_id} is already being processed")
            return
        
        task = asyncio.create_task(
            self.process_document_task(document_id, source_type, source, metadata, is_retry)
        )
        self.active_tasks[document_id] = task
        logger.info(f"Started processing task for document {document_id} (retry: {is_retry})")
    
    def cancel_processing(self, document_id: str):
        """Cancel document processing"""
        if document_id in self.active_tasks:
            self.active_tasks[document_id].cancel()
            del self.active_tasks[document_id]
            logger.info(f"Cancelled processing for document {document_id}")


# Global task manager instance
_task_manager: Optional[TaskManager] = None


def get_task_manager() -> TaskManager:
    """Get task manager instance"""
    global _task_manager
    if _task_manager is None:
        _task_manager = TaskManager()
    return _task_manager

