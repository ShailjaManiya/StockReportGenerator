"""
Production-ready LangGraph for stock insight generation
"""
import logging
from typing import Dict, Any, TypedDict
from langgraph.graph import StateGraph, END
from langgraph.graph.graph import CompiledGraph

from node.ticker_resolver_node import ticker_resolver_node
from node.query_handler import query_handler_node
from node.price_node import price_node
from node.fundamentals_node import fundamentals_node
from node.news_node import news_node
from node.summary_node import summary_node

logger = logging.getLogger(__name__)


class InsightState(TypedDict):
    """State schema for the insight graph"""
    query: str
    ticker: str
    retrieved_context: list  # RAG retrieved context from ChromaDB
    price_data: Dict[str, Any]
    fundamentals_data: Dict[str, Any]
    news: list
    summary: str
    error: str


def create_insight_graph() -> CompiledGraph:
    """
    Create and compile the LangGraph for stock insight generation
    
    Flow:
    1. ticker_resolver -> Extract/validate ticker
    2. query_handler -> Retrieve relevant documents from ChromaDB (RAG)
    3. fetch_price -> Get price data
    4. fetch_fundamentals -> Get fundamentals
    5. fetch_news -> Get recent news
    6. generate_summary -> Generate comprehensive report with RAG context
    """
    
    # Create graph
    workflow = StateGraph(InsightState)
    
    # Add nodes
    workflow.add_node("ticker_resolver", ticker_resolver_node)
    workflow.add_node("query_handler", query_handler_node)  # RAG retrieval
    workflow.add_node("fetch_price", price_node)
    workflow.add_node("fetch_fundamentals", fundamentals_node)
    workflow.add_node("fetch_news", news_node)
    workflow.add_node("generate_summary", summary_node)
    
    # Define edges
    workflow.set_entry_point("ticker_resolver")
    
    # Flow: ticker_resolver -> query_handler (RAG) -> fetch_price -> fetch_fundamentals -> fetch_news -> generate_summary -> END
    # Note: All nodes will execute sequentially even if some data is missing
    workflow.add_edge("ticker_resolver", "query_handler")
    workflow.add_edge("query_handler", "fetch_price")
    workflow.add_edge("fetch_price", "fetch_fundamentals")
    workflow.add_edge("fetch_fundamentals", "fetch_news")
    workflow.add_edge("fetch_news", "generate_summary")
    workflow.add_edge("generate_summary", END)
    
    # Compile graph
    app = workflow.compile()
    
    logger.info("Insight graph created and compiled successfully")
    return app


# Global graph instance
_insight_graph: CompiledGraph = None


def get_insight_graph() -> CompiledGraph:
    """Get or create the insight graph instance"""
    global _insight_graph
    if _insight_graph is None:
        _insight_graph = create_insight_graph()
    return _insight_graph


async def run_insight_analysis(query: str, ticker: str = None) -> Dict[str, Any]:
    """
    Run the complete insight analysis pipeline
    
    Args:
        query: User query about the stock
        ticker: Optional ticker symbol (will be extracted from query if not provided)
        
    Returns:
        Complete insight data including summary
    """
    try:
        # Initialize state
        initial_state: InsightState = {
            "query": query,
            "ticker": ticker or "",
            "retrieved_context": [],  # RAG context
            "price_data": {},
            "fundamentals_data": {},
            "news": [],
            "summary": "",
            "error": ""
        }
        
        # Get graph
        graph = get_insight_graph()
        
        # Run graph
        logger.info(f"Running insight analysis for query: {query}, ticker: {ticker}")
        result = await graph.ainvoke(initial_state)
        
        return result
        
    except Exception as e:
        logger.error(f"Error running insight analysis: {e}")
        return {
            "query": query,
            "ticker": ticker or "",
            "error": f"Analysis failed: {str(e)}",
            "summary": f"Error: {str(e)}"
        }

