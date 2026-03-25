"""
Server initialization module
Handles MongoDB connection and app initialization
"""
from fastapi import FastAPI
from motor.motor_asyncio import AsyncIOMotorClient
from typing import Optional
import logging
import os
import chromadb
from chromadb.config import Settings as ChromaSettings

# Disable ChromaDB telemetry before importing
os.environ["ANONYMIZED_TELEMETRY"] = "False"

from config import settings
from services.retry_scheduler import get_retry_scheduler

logger = logging.getLogger(__name__)

# Global MongoDB client
mongodb_client: Optional[AsyncIOMotorClient] = None
mongodb_db = None

# Global ChromaDB client
chroma_client: Optional[chromadb.ClientAPI] = None
chroma_collection = None


async def connect_to_mongo():
    """Create database connection"""
    global mongodb_client, mongodb_db
    try:
        mongodb_client = AsyncIOMotorClient(settings.MONGODB_URL)
        mongodb_db = mongodb_client[settings.MONGODB_DB_NAME]
        # Test connection
        await mongodb_client.admin.command('ping')
        logger.info(f"Connected to MongoDB ")
    except Exception as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        raise


async def connect_to_chroma():
    """Create ChromaDB connection"""
    global chroma_client, chroma_collection
    try:
        # Disable ChromaDB telemetry to avoid errors
        os.environ["ANONYMIZED_TELEMETRY"] = "False"
        
        # Suppress ChromaDB telemetry errors in logging
        telemetry_logger = logging.getLogger("chromadb.telemetry")
        telemetry_logger.setLevel(logging.CRITICAL)
        
        # Create directory if it doesn't exist
        # In Vercel, filesystem is read-only except /tmp, so path should already be /tmp/chroma_db
        os.makedirs(settings.CHROMA_DB_PATH, exist_ok=True)
        
        # chroma_client = chromadb.PersistentClient(
        #     path=settings.CHROMA_DB_PATH,
        #     settings=ChromaSettings(
        #         anonymized_telemetry=False,
        #         allow_reset=True
        #     )
        # )
        
        # # Get or create collection
        # chroma_collection = chroma_client.get_or_create_collection(
        #     name=settings.CHROMA_COLLECTION_NAME,
        #     metadata={"hnsw:space": "cosine"}
        # )
        chroma_client = chromadb.PersistentClient(
            path=settings.CHROMA_DB_PATH,
            settings=chromadb.config.Settings(
                chroma_db_impl="duckdb+parquet",
                persist_directory=settings.CHROMA_DB_PATH
            )
        )
        chroma_collection = chroma_client.get_or_create_collection(
            name=settings.CHROMA_COLLECTION_NAME
        )
        
        logger.info(f"Connected to ChromaDB: {settings.CHROMA_DB_PATH}")
        logger.info(f"Collection: {settings.CHROMA_COLLECTION_NAME}")
    except Exception as e:
        logger.error(f"Failed to connect to ChromaDB: {e}")
        raise


async def close_mongo_connection():
    """Close database connection"""
    global mongodb_client
    if mongodb_client:
        mongodb_client.close()
        logger.info("Disconnected from MongoDB")


def get_chroma_collection():
    """Get ChromaDB collection instance"""
    return chroma_collection


def get_database():
    """Get database instance"""
    return mongodb_db


def init(app: FastAPI):
    """
    Initialize server components
    This function is called from app.py with the FastAPI app instance
    """
    @app.on_event("startup")
    async def startup_event():
        """Startup event handler"""
        await connect_to_mongo()
        await connect_to_chroma()
        
        # Start retry scheduler
        retry_scheduler = get_retry_scheduler()
        retry_scheduler.start()
        
        logger.info("Server startup complete")
    
    @app.on_event("shutdown")
    async def shutdown_event():
        """Shutdown event handler"""
        # Stop retry scheduler
        retry_scheduler = get_retry_scheduler()
        retry_scheduler.stop()
        
        await close_mongo_connection()
        logger.info("Server shutdown complete")
    
    logger.info("Server initialization configured")

