"""
News data fetching node for LangGraph
"""
import httpx
import logging
from typing import Dict, Any
from tools.news_service import serper_news, get_news_query_for_ticker
from config import settings

logger = logging.getLogger(__name__)


async def news_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fetch news data for the ticker
    
    Args:
        state: Graph state containing 'ticker'
        
    Returns:
        Updated state with 'news'
    """
    ticker = state.get("ticker")
    if not ticker:
        logger.error("No ticker found in state for news node")
        return {"news": [], "error": "No ticker provided"}
    
    try:
        # Get API key from settings (you may need to add SERPER_API_KEY to config)
        api_key = getattr(settings, "SERPER_API_KEY", None) or ""
        
        if not api_key:
            logger.warning("No SERPER_API_KEY found, returning empty news")
            return {"news": []}
        
        async with httpx.AsyncClient() as session:
            # Generate news query
            query = get_news_query_for_ticker(ticker)
            
            # Fetch news
            news_items = await serper_news(query, api_key, session)
            
            # Limit to top 10 most relevant news items
            news_items = news_items[:10] if news_items else []
            
            logger.info(f"Successfully fetched {len(news_items)} news items for {ticker}")
            return {"news": news_items}
            
    except Exception as e:
        logger.error(f"Error in news_node for {ticker}: {e}")
        return {"news": [], "error": f"News fetch failed: {str(e)}"}

