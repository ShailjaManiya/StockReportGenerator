"""
Background retry scheduler for failed/pending documents
Runs every 24 hours to retry documents that failed or are still pending
"""
import asyncio
import logging
from datetime import datetime, timedelta
from typing import List

from models.document import DocumentStatus, DocumentSourceType

logger = logging.getLogger(__name__)


class RetryScheduler:
    """Scheduler for retrying failed/pending documents"""
    
    def __init__(self):
        self.is_running = False
        self.task: asyncio.Task = None
    
    async def retry_pending_documents(self):
        """
        Retry documents that are pending or failed
        Only retries documents with retry_count < 2
        Skips documents that are currently being processed
        """
        try:
            # Lazy imports to avoid circular dependency
            from server import get_database
            from services.task_manager import get_task_manager
            
            db = get_database()
            if db is None:
                logger.warning("Database not available, skipping retry job")
                return
            
            # Find documents that need retry
            # Status: PENDING or FAILED
            # retry_count < 2
            # Not currently being processed (check active_tasks)
            task_manager = get_task_manager()
            
            query = {
                "$or": [
                    {"status": DocumentStatus.PENDING.value},
                    {"status": DocumentStatus.FAILED.value}
                ],
                "retry_count": {"$lt": 2}
            }
            
            documents = await db.documents.find(query).to_list(length=None)
            
            logger.info(f"Found {len(documents)} documents to retry")
            
            retried_count = 0
            skipped_count = 0
            
            for doc in documents:
                document_id = doc["id"]
                
                # Skip if currently being processed
                if document_id in task_manager.active_tasks:
                    logger.debug(f"Skipping document {document_id} - currently being processed")
                    skipped_count += 1
                    continue
                
                # Check if document is in processing state (shouldn't retry)
                if doc["status"] == DocumentStatus.PROCESSING.value:
                    logger.debug(f"Skipping document {document_id} - status is processing")
                    skipped_count += 1
                    continue
                
                # Start retry processing
                try:
                    source_type = DocumentSourceType(doc["source_type"])
                    source = doc["source"]
                    metadata = doc.get("metadata", {})
                    
                    # Reset status to pending for retry
                    await db.documents.update_one(
                        {"id": document_id},
                        {
                            "$set": {
                                "status": DocumentStatus.PENDING.value,
                                "updated_at": datetime.utcnow(),
                                "error": None
                            }
                        }
                    )
                    
                    # Start processing with retry flag
                    task_manager.start_processing(
                        document_id=document_id,
                        source_type=source_type,
                        source=source,
                        metadata=metadata,
                        is_retry=True
                    )
                    
                    retried_count += 1
                    logger.info(f"Queued document {document_id} for retry (attempt {doc.get('retry_count', 0) + 1})")
                    
                    # Small delay to avoid overwhelming the system
                    await asyncio.sleep(0.5)
                    
                except Exception as e:
                    logger.error(f"Error retrying document {document_id}: {e}")
                    # Mark as failed if retry count would exceed limit
                    retry_count = doc.get("retry_count", 0)
                    if retry_count >= 1:
                        await db.documents.update_one(
                            {"id": document_id},
                            {
                                "$set": {
                                    "status": DocumentStatus.FAILED.value,
                                    "error": f"Retry failed: {str(e)}",
                                    "updated_at": datetime.utcnow()
                                }
                            }
                        )
            
            logger.info(f"Retry job completed: {retried_count} documents queued, {skipped_count} skipped")
            
        except Exception as e:
            logger.error(f"Error in retry job: {e}")
    
    async def run_periodic_retry(self):
        """Run retry job every 24 hours"""
        while True:
            try:
                logger.info("Starting periodic retry job for pending/failed documents")
                await self.retry_pending_documents()
                
                # Wait 24 hours (86400 seconds)
                await asyncio.sleep(86400)
                
            except asyncio.CancelledError:
                logger.info("Retry scheduler cancelled")
                break
            except Exception as e:
                logger.error(f"Error in periodic retry scheduler: {e}")
                # Wait 1 hour before retrying the scheduler itself
                await asyncio.sleep(3600)
    
    def start(self):
        """Start the periodic retry scheduler"""
        if self.is_running:
            logger.warning("Retry scheduler is already running")
            return
        
        self.is_running = True
        self.task = asyncio.create_task(self.run_periodic_retry())
        logger.info("Retry scheduler started (runs every 24 hours)")
    
    def stop(self):
        """Stop the periodic retry scheduler"""
        if not self.is_running:
            return
        
        self.is_running = False
        if self.task:
            self.task.cancel()
        logger.info("Retry scheduler stopped")


# Global scheduler instance
_retry_scheduler: RetryScheduler = None


def get_retry_scheduler() -> RetryScheduler:
    """Get retry scheduler instance"""
    global _retry_scheduler
    if _retry_scheduler is None:
        _retry_scheduler = RetryScheduler()
    return _retry_scheduler

