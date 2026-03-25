"""
RAG Query Handler Node - Retrieves relevant documents from ChromaDB vector store
"""
import logging
from typing import Dict, Any, List
from langchain_openai import OpenAIEmbeddings
from server import get_chroma_collection
from config import settings

logger = logging.getLogger(__name__)


async def query_handler_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Retrieve relevant documents from ChromaDB based on user query
    
    Args:
        state: Graph state containing 'query' and optionally 'ticker'
        
    Returns:
        Updated state with 'retrieved_context' containing relevant document chunks
    """
    query = state.get("query", "")
    ticker = state.get("ticker", "")
    
    if not query:
        logger.warning("No query provided for RAG retrieval")
        return {"retrieved_context": []}
    
    try:
        collection = get_chroma_collection()
        
        if not collection:
            logger.warning("ChromaDB collection not available for RAG retrieval")
            return {"retrieved_context": []}
        
        # Check if collection has any documents
        count = collection.count()
        if count == 0:
            logger.info("ChromaDB collection is empty, skipping RAG retrieval")
            return {"retrieved_context": []}
        
        # Create embedding for the query
        embeddings = OpenAIEmbeddings(
            model=settings.OPENAI_EMBEDDING_MODEL,
            openai_api_key=settings.OPENAI_API_KEY
        )
        
        # Generate query embedding
        query_embedding = await embeddings.aembed_query(query)
        
        # Also search with ticker if available to get more relevant results
        search_query = query
        if ticker:
            search_query = f"{query} {ticker}"
            query_embedding = await embeddings.aembed_query(search_query)
        
        # Search ChromaDB for similar documents
        # Get top 5 most relevant chunks
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=5,
            include=["documents", "metadatas", "distances"]
        )
        
        # Extract retrieved context
        retrieved_chunks = []
        if results.get("documents") and len(results["documents"][0]) > 0:
            documents = results["documents"][0]
            metadatas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
            distances = results.get("distances", [[]])[0] if results.get("distances") else []
            
            for i, doc in enumerate(documents):
                metadata = metadatas[i] if i < len(metadatas) else {}
                distance = distances[i] if i < len(distances) else 1.0
                
                # Only include chunks with reasonable similarity (distance < 0.7)
                if distance < 0.7:
                    retrieved_chunks.append({
                        "content": doc,
                        "metadata": metadata,
                        "similarity_score": 1 - distance,  # Convert distance to similarity
                        "document_id": metadata.get("document_id", "unknown"),
                        "chunk_index": metadata.get("chunk_index", -1)
                    })
        
        logger.info(f"Retrieved {len(retrieved_chunks)} relevant chunks from ChromaDB for query: {query[:50]}...")
        
        return {"retrieved_context": retrieved_chunks}
        
    except Exception as e:
        logger.error(f"Error in query_handler_node: {e}", exc_info=True)
        # Don't fail the entire pipeline if RAG retrieval fails
        return {"retrieved_context": [], "error": f"RAG retrieval failed: {str(e)}"}

