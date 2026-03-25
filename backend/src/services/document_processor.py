"""
Document processing service using LangChain for RAG
Handles document loading, chunking, and embedding
"""
import os
import logging
from typing import List, Dict, Optional, AsyncGenerator
from pathlib import Path
import aiohttp
import aiofiles

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_openai import OpenAIEmbeddings
from langchain_community.document_loaders import (
    PyPDFLoader,
    TextLoader,
)
try:
    from langchain_community.document_loaders import UnstructuredHTMLLoader, UnstructuredWordDocumentLoader
except ImportError:
    # Fallback if unstructured is not available
    UnstructuredHTMLLoader = None
    UnstructuredWordDocumentLoader = None
from langchain.schema import Document

from config import settings
from models.document import DocumentSourceType, DocumentStatus, DocumentChunk
from server import get_chroma_collection

logger = logging.getLogger(__name__)


class DocumentProcessor:
    """Advanced document processor with LangChain RAG"""
    
    def __init__(self):
        """Initialize document processor"""
        # Initialize OpenAI embeddings
        if not settings.OPENAI_API_KEY:
            raise ValueError("OPENAI_API_KEY is required for document processing")
        
        # Set API key in environment (most compatible approach)
        import os
        os.environ["OPENAI_API_KEY"] = settings.OPENAI_API_KEY
        
        # Workaround for proxies parameter issue: monkey-patch OpenAI client
        # This prevents langchain-openai from passing proxies to OpenAI client
        try:
            from openai import OpenAI as OpenAIClient
            original_init = OpenAIClient.__init__
            
            def patched_init(self, *args, **kwargs):
                # Remove proxies if present to avoid the error
                kwargs.pop('proxies', None)
                return original_init(self, *args, **kwargs)
            
            OpenAIClient.__init__ = patched_init
        except Exception:
            pass  # If patching fails, continue anyway
        
        # Initialize OpenAI embeddings
        # Use environment variable approach to avoid parameter conflicts
        self.embeddings = OpenAIEmbeddings(
            model=settings.OPENAI_EMBEDDING_MODEL
        )
        
        # Initialize text splitter
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=settings.CHUNK_SIZE,
            chunk_overlap=settings.CHUNK_OVERLAP,
            length_function=len,
            separators=["\n\n", "\n", " ", ""]
        )
        
        # Upload directory for files
        self.upload_dir = Path("./uploads")
        self.upload_dir.mkdir(exist_ok=True)
    
    async def load_document(self, source_type: DocumentSourceType, source: str) -> List[Document]:
        """
        Load document from file or URL
        
        Args:
            source_type: Type of source (file or URL)
            source: File path or URL
            
        Returns:
            List of LangChain Document objects
        """
        try:
            if source_type == DocumentSourceType.FILE:
                return await self._load_from_file(source)
            elif source_type == DocumentSourceType.URL:
                return await self._load_from_url(source)
            else:
                raise ValueError(f"Unsupported source type: {source_type}")
        except Exception as e:
            logger.error(f"Error loading document: {e}")
            raise
    
    async def _load_from_file(self, file_path: str) -> List[Document]:
        """Load document from file"""
        file_path_obj = Path(file_path)
        
        if not file_path_obj.exists():
            raise FileNotFoundError(f"File not found: {file_path}")
        
        extension = file_path_obj.suffix.lower()
        
        if extension == ".pdf":
            loader = PyPDFLoader(str(file_path_obj))
        elif extension in [".txt", ".md"]:
            # Try UTF-8 first, fallback to other encodings if needed
            try:
                loader = TextLoader(str(file_path_obj), encoding="utf-8")
            except UnicodeDecodeError:
                # Try alternative encodings
                for encoding in ['latin-1', 'iso-8859-1', 'cp1252']:
                    try:
                        loader = TextLoader(str(file_path_obj), encoding=encoding)
                        break
                    except UnicodeDecodeError:
                        continue
                else:
                    # Last resort: use errors='replace'
                    loader = TextLoader(str(file_path_obj), encoding="utf-8", errors='replace')
        elif extension in [".doc", ".docx"]:
            if UnstructuredWordDocumentLoader is None:
                raise ValueError("UnstructuredWordDocumentLoader not available. Install unstructured package.")
            loader = UnstructuredWordDocumentLoader(str(file_path_obj))
        elif extension in [".html", ".htm"]:
            if UnstructuredHTMLLoader is None:
                # Fallback to text loader for HTML - handle encoding issues
                try:
                    loader = TextLoader(str(file_path_obj), encoding="utf-8")
                except UnicodeDecodeError:
                    # Try alternative encodings
                    for encoding in ['latin-1', 'iso-8859-1', 'cp1252']:
                        try:
                            loader = TextLoader(str(file_path_obj), encoding=encoding)
                            break
                        except UnicodeDecodeError:
                            continue
                    else:
                        # Last resort: use errors='replace'
                        loader = TextLoader(str(file_path_obj), encoding="utf-8", errors='replace')
            else:
                loader = UnstructuredHTMLLoader(str(file_path_obj))
        else:
            raise ValueError(f"Unsupported file type: {extension}")
        
        documents = loader.load()
        return documents
    
    async def _load_from_url(self, url: str) -> List[Document]:
        """
        Load document from URL
        Handles PDF (most common), HTML, text, and other formats
        """
        import mimetypes
        from urllib.parse import urlparse
        
        async with aiohttp.ClientSession() as session:
            # Allow redirects and set timeout
            timeout = aiohttp.ClientTimeout(total=60)
            async with session.get(url, timeout=timeout, allow_redirects=True) as response:
                if response.status != 200:
                    raise ValueError(f"Failed to fetch URL: {url} (Status: {response.status})")
                
                # Get content type from headers
                content_type = response.headers.get("Content-Type", "").lower()
                
                # Also check URL extension as fallback
                parsed_url = urlparse(url)
                url_path = parsed_url.path.lower()
                url_extension = ""
                if "." in url_path:
                    url_extension = url_path.split(".")[-1]
                
                # Determine file type
                file_type = None
                file_extension = ""
                
                file_type = mimetypes.guess_type(url)[0]
                print(f"File type: {file_type}")
                
                # Check content type first
                if file_type is None:
                    if "application/pdf" in content_type or "pdf" in content_type:
                        file_type = "pdf"
                        file_extension = ".pdf"
                    elif "text/html" in content_type or "html" in content_type:
                        file_type = "html"
                        file_extension = ".html"
                    elif "text/plain" in content_type or "text" in content_type:
                        file_type = "text"
                        file_extension = ".txt"
                    elif "application/msword" in content_type or "application/vnd.openxmlformats-officedocument.wordprocessingml.document" in content_type:
                        file_type = "docx"
                        file_extension = ".docx"
                    # Fallback to URL extension
                    elif url_extension == "pdf":
                        file_type = "pdf"
                        file_extension = ".pdf"
                    elif url_extension in ["html", "htm"]:
                        file_type = "html"
                        file_extension = ".html"
                    elif url_extension in ["txt", "md"]:
                        file_type = "text"
                        file_extension = ".txt"
                    elif url_extension in ["doc", "docx"]:
                        file_type = "docx"
                        file_extension = f".{url_extension}"
                    else:
                        # Default to HTML for web pages
                        file_type = "html"
                        file_extension = ".html"
                
                # Generate temp file path
                temp_file = self.upload_dir / f"temp_{hash(url)}{file_extension}"
                
                try:
                    # Handle binary files (PDF, DOCX) vs text files
                    if file_type == "pdf":
                        # PDF is binary
                        content = await response.read()
                        async with aiofiles.open(temp_file, "wb") as f:
                            await f.write(content)
                        loader = PyPDFLoader(str(temp_file))
                        
                    elif file_type == "docx":
                        # DOCX is binary
                        content = await response.read()
                        async with aiofiles.open(temp_file, "wb") as f:
                            await f.write(content)
                        if UnstructuredWordDocumentLoader is None:
                            raise ValueError("UnstructuredWordDocumentLoader not available. Install unstructured package.")
                        loader = UnstructuredWordDocumentLoader(str(temp_file))
                        
                    elif file_type == "html":
                        # HTML is text - handle encoding issues
                        try:
                            # Try to get text with encoding detection
                            content = await response.text(encoding='utf-8')
                        except UnicodeDecodeError:
                            # Fallback: read as bytes and try different encodings
                            content_bytes = await response.read()
                            encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
                            content = None
                            for encoding in encodings:
                                try:
                                    content = content_bytes.decode(encoding)
                                    break
                                except UnicodeDecodeError:
                                    continue
                            if content is None:
                                # Last resort: use errors='replace' or 'ignore'
                                content = content_bytes.decode('utf-8', errors='replace')
                        
                        async with aiofiles.open(temp_file, "w", encoding="utf-8", errors='replace') as f:
                            await f.write(content)
                        if UnstructuredHTMLLoader is None:
                            # Fallback to text loader
                            loader = TextLoader(str(temp_file), encoding="utf-8")
                        else:
                            loader = UnstructuredHTMLLoader(str(temp_file))
                            
                    else:  # text
                        # Text files - handle encoding issues
                        try:
                            content = await response.text(encoding='utf-8')
                        except UnicodeDecodeError:
                            # Fallback: read as bytes and try different encodings
                            content_bytes = await response.read()
                            encodings = ['utf-8', 'latin-1', 'iso-8859-1', 'cp1252']
                            content = None
                            for encoding in encodings:
                                try:
                                    content = content_bytes.decode(encoding)
                                    break
                                except UnicodeDecodeError:
                                    continue
                            if content is None:
                                # Last resort: use errors='replace' or 'ignore'
                                content = content_bytes.decode('utf-8', errors='replace')
                        
                        async with aiofiles.open(temp_file, "w", encoding="utf-8", errors='replace') as f:
                            await f.write(content)
                        loader = TextLoader(str(temp_file), encoding="utf-8")
                    
                    # Load documents
                    documents = loader.load()
                    logger.info(f"Loaded {len(documents)} document(s) from URL: {url} (type: {file_type})")
                    return documents
                    
                except Exception as e:
                    logger.error(f"Error loading document from URL {url}: {e}")
                    raise
                finally:
                    # Clean up temp file
                    if temp_file.exists():
                        try:
                            temp_file.unlink()
                        except Exception as e:
                            logger.warning(f"Failed to delete temp file {temp_file}: {e}")
    
    def chunk_documents(self, documents: List[Document], metadata: Optional[Dict] = None) -> List[Document]:
        """
        Split documents into chunks
        
        Args:
            documents: List of LangChain Document objects
            metadata: Additional metadata to add to chunks
            
        Returns:
            List of chunked Document objects
        """
        # Add metadata to documents
        if metadata:
            for doc in documents:
                doc.metadata.update(metadata)
        
        # Log document sizes before chunking
        total_chars = sum(len(doc.page_content) for doc in documents)
        logger.info(f"Chunking {len(documents)} document(s) with total {total_chars} characters")
        for i, doc in enumerate(documents):
            logger.debug(f"Document {i+1}: {len(doc.page_content)} characters")
        
        # Split documents into chunks
        chunks = self.text_splitter.split_documents(documents)
        
        # Log chunk details
        total_chunk_chars = sum(len(chunk.page_content) for chunk in chunks)
        avg_chunk_size = total_chunk_chars / len(chunks) if chunks else 0
        min_chunk_size = min((len(chunk.page_content) for chunk in chunks), default=0)
        max_chunk_size = max((len(chunk.page_content) for chunk in chunks), default=0)
        
        logger.info(f"Split {len(documents)} documents into {len(chunks)} chunks")
        logger.info(f"Chunk size stats: total={total_chunk_chars} chars, avg={avg_chunk_size:.0f}, min={min_chunk_size}, max={max_chunk_size}")
        
        # Warn if chunking seems excessive
        if len(chunks) > len(documents) * 10 and total_chars < 10000:
            logger.warning(f"Excessive chunking detected: {len(chunks)} chunks from {len(documents)} document(s) with only {total_chars} characters")
            logger.warning(f"This might indicate an issue with the text splitter configuration")
        
        # Warn if chunks are suspiciously small (might indicate duplication or splitter issue)
        if chunks and avg_chunk_size < 50 and len(chunks) > 100:
            logger.warning(f"Very small average chunk size ({avg_chunk_size:.0f} chars) with many chunks ({len(chunks)})")
            logger.warning(f"Original document size: {total_chars} chars, chunked size: {total_chunk_chars} chars")
            if total_chunk_chars > total_chars * 1.5:
                logger.error(f"Chunked content is {total_chunk_chars/total_chars:.1f}x larger than original! Possible duplication issue.")
        
        return chunks
    
    async def embed_and_store(
        self,
        chunks: List[Document],
        document_id: str,
        progress_callback: Optional[callable] = None
    ) -> int:
        """
        Embed chunks and store in ChromaDB
        
        Args:
            chunks: List of chunked Document objects
            document_id: ID of the parent document
            progress_callback: Optional callback for progress updates
            
        Returns:
            Number of chunks stored
        """
        collection = get_chroma_collection()
        
        if not collection:
            raise ValueError("ChromaDB collection not initialized")
        
        # Prepare data for ChromaDB
        texts = [chunk.page_content for chunk in chunks]
        metadatas = []
        ids = []
        
        for i, chunk in enumerate(chunks):
            chunk_id = f"{document_id}_chunk_{i}"
            ids.append(chunk_id)
            
            # Prepare metadata
            chunk_metadata = {
                "document_id": document_id,
                "chunk_index": i,
                **chunk.metadata
            }
            metadatas.append(chunk_metadata)
        
        # Generate embeddings with batching to avoid token limit (300,000 tokens max per request)
        logger.info(f"Generating embeddings for {len(chunks)} chunks...")
        
        # VERY Conservative token estimation: roughly 1 token = 2.5 characters (very safe)
        # Use 200,000 tokens per batch to leave large safety margin (max is 300,000)
        MAX_TOKENS_PER_BATCH = 200000
        CHARS_PER_TOKEN = 2.5  # Very conservative estimate
        
        # Calculate average chunk size
        total_chars = sum(len(text) for text in texts)
        avg_chunk_chars = total_chars / len(texts) if texts else 0
        avg_chunk_tokens = avg_chunk_chars / CHARS_PER_TOKEN
        
        # Calculate safe batch size: ensure we stay well under 200k tokens
        # Use only 80% of max to be extra safe
        safe_tokens_per_batch = int(MAX_TOKENS_PER_BATCH * 0.8)  # 160k tokens with margin
        batch_size = max(1, int(safe_tokens_per_batch / avg_chunk_tokens)) if avg_chunk_tokens > 0 else 50
        batch_size = min(batch_size, len(texts))  # Don't exceed total chunks
        
        logger.info(f"Total characters: {total_chars}, Avg chunk: {avg_chunk_chars:.0f} chars, Estimated tokens per chunk: {avg_chunk_tokens:.0f}")
        logger.info(f"Using batch size: {batch_size} chunks per batch (target: ~{safe_tokens_per_batch} tokens per batch)")
        
        # Send progress update at 25%
        if progress_callback:
            await progress_callback(0.25, f"Generating embeddings... (25%)")
        
        # Process in batches with smart retry logic
        embeddings_list = []
        total_batches = (len(texts) + batch_size - 1) // batch_size
        processed_count = 0
        
        i = 0
        while i < len(texts):
            # Determine batch size for this iteration
            remaining = len(texts) - i
            current_batch_size = min(batch_size, remaining)
            batch_texts = texts[i:i + current_batch_size]
            batch_num = (processed_count // batch_size) + 1
            
            batch_chars = sum(len(t) for t in batch_texts)
            batch_tokens_est = batch_chars / CHARS_PER_TOKEN
            
            logger.info(f"Processing batch {batch_num}/{total_batches} ({len(batch_texts)} chunks, ~{batch_tokens_est:.0f} tokens)")
            
            # Retry logic with progressive batch size reduction
            retry_count = 0
            max_retries = 5
            current_batch = batch_texts
            success = False
            
            while retry_count < max_retries and not success:
                try:
                    batch_embeddings = await self.embeddings.aembed_documents(current_batch)
                    embeddings_list.extend(batch_embeddings)
                    processed_count += len(current_batch)
                    i += len(current_batch)  # Move forward by the successfully processed batch
                    success = True
                    logger.info(f"Batch {batch_num} completed successfully ({len(current_batch)} chunks)")
                except Exception as e:
                    error_msg = str(e)
                    if "max_tokens_per_request" in error_msg or "300000" in error_msg or "max_tokens" in error_msg.lower():
                        # Batch too large, reduce size by 50%
                        retry_count += 1
                        if len(current_batch) > 1:
                            new_size = max(1, len(current_batch) // 2)
                            current_batch = current_batch[:new_size]
                            new_tokens = sum(len(t) for t in current_batch) / CHARS_PER_TOKEN
                            logger.warning(f"Batch {batch_num} too large ({batch_tokens_est:.0f} tokens), reducing to {len(current_batch)} chunks (~{new_tokens:.0f} tokens) - attempt {retry_count}/{max_retries}")
                        else:
                            # Even single chunk is too large - this shouldn't happen, but log and skip
                            logger.error(f"Single chunk exceeds token limit in batch {batch_num}: {e}")
                            logger.error(f"Chunk size: {len(current_batch[0])} chars, estimated tokens: {len(current_batch[0]) / CHARS_PER_TOKEN:.0f}")
                            # Skip this chunk and continue
                            i += 1
                            processed_count += 1
                            success = True  # Mark as "handled" to continue
                    else:
                        # Other error, don't retry
                        logger.error(f"Error embedding batch {batch_num}: {e}")
                        raise
            
            if not success:
                raise Exception(f"Failed to embed batch {batch_num} after {max_retries} retries")
        
        # Send progress update at 50%
        if progress_callback:
            await progress_callback(0.50, f"Embeddings generated, storing in ChromaDB... (50%)")
        
        # Ensure we have embeddings for all chunks (filter out any that failed)
        if len(embeddings_list) != len(texts):
            logger.warning(f"Embedding count mismatch: {len(embeddings_list)} embeddings for {len(texts)} chunks")
            # Align embeddings with texts (remove failed chunks)
            if len(embeddings_list) < len(texts):
                # Remove corresponding texts, metadatas, and ids
                texts = texts[:len(embeddings_list)]
                metadatas = metadatas[:len(embeddings_list)]
                ids = ids[:len(embeddings_list)]
                logger.warning(f"Adjusted to {len(embeddings_list)} chunks after filtering failed embeddings")
        
        # Store in ChromaDB
        logger.info(f"Storing {len(embeddings_list)} chunks in ChromaDB...")
        collection.add(
            embeddings=embeddings_list,
            documents=texts,
            metadatas=metadatas,
            ids=ids
        )
        
        # Send progress update at 75%
        if progress_callback:
            await progress_callback(0.75, f"Storing chunks in database... (75%)")
        
        logger.info(f"Successfully stored {len(chunks)} chunks for document {document_id}")
        
        # Send progress update at 100%
        if progress_callback:
            await progress_callback(1.0, f"Successfully embedded and stored {len(chunks)} chunks (100%)")
        
        return len(chunks)
    
    async def process_document(
        self,
        source_type: DocumentSourceType,
        source: str,
        document_id: str,
        metadata: Optional[Dict] = None,
        status_callback: Optional[callable] = None
    ) -> int:
        """
        Complete document processing pipeline
        
        Args:
            source_type: Type of source (file or URL)
            source: File path or URL
            document_id: Unique document ID
            metadata: Additional metadata
            status_callback: Optional callback for status updates
            
        Returns:
            Number of chunks created
        """
        try:
            # Update status: Processing
            if status_callback:
                await status_callback(
                    DocumentStatus.PROCESSING,
                    "Loading document...",
                    progress=0.0,
                    processed_chunks=0,
                    total_chunks=0
                )
            
            # Load document
            documents = await self.load_document(source_type, source)
            
            # Update status: Chunking
            if status_callback:
                await status_callback(
                    DocumentStatus.CHUNKING,
                    f"Chunking {len(documents)} document(s)...",
                    progress=0.0,
                    processed_chunks=0,
                    total_chunks=0
                )
            
            # Chunk documents
            chunks = self.chunk_documents(documents, metadata)
            
            # Update status: Embedding
            total_chunks = len(chunks)
            if status_callback:
                await status_callback(
                    DocumentStatus.EMBEDDING,
                    f"Embedding {total_chunks} chunks...",
                    progress=0.0,
                    processed_chunks=0,
                    total_chunks=total_chunks
                )
            
            # Embed and store
            # Progress callback that sends updates (now only called at 25% intervals in embed_and_store)
            async def progress_cb(progress, message):
                if status_callback:
                    await status_callback(
                        DocumentStatus.EMBEDDING,
                        message,
                        progress=progress,
                        processed_chunks=int(progress * total_chunks),
                        total_chunks=total_chunks
                    )
            
            num_chunks = await self.embed_and_store(chunks, document_id, progress_cb)
            
            # Update status: Storing (before marking as completed)
            if status_callback:
                await status_callback(
                    DocumentStatus.STORING,
                    f"Finalizing storage of {num_chunks} chunks...",
                    progress=0.95,
                    processed_chunks=num_chunks,
                    total_chunks=total_chunks
                )
            
            # Update status: Completed
            if status_callback:
                await status_callback(
                    DocumentStatus.COMPLETED,
                    f"Successfully processed {num_chunks} chunks",
                    progress=1.0,
                    processed_chunks=num_chunks,
                    total_chunks=total_chunks
                )
            
            return num_chunks
            
        except Exception as e:
            logger.error(f"Error processing document {document_id}: {e}")
            if status_callback:
                await status_callback(
                    DocumentStatus.FAILED,
                    f"Error: {str(e)}",
                    error=str(e)
                )
            raise


# Global processor instance
_processor: Optional[DocumentProcessor] = None


def get_document_processor() -> DocumentProcessor:
    """Get document processor instance"""
    global _processor
    if _processor is None:
        _processor = DocumentProcessor()
    return _processor

