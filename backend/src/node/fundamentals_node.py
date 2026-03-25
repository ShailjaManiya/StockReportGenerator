"""
Fundamentals data fetching node for LangGraph
"""
import httpx
import logging
from typing import Dict, Any
from tools.fundamentals_service import fetch_overview
from config import settings

logger = logging.getLogger(__name__)


async def fundamentals_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fetch fundamentals data for the ticker
    
    Args:
        state: Graph state containing 'ticker'
        
    Returns:
        Updated state with 'fundamentals_data'
    """
    ticker = state.get("ticker")
    if not ticker:
        logger.error("No ticker found in state for fundamentals node")
        return {"fundamentals_data": None, "error": "No ticker provided"}
    
    try:
        # Get API key from settings (you may need to add ALPHA_VANTAGE_API_KEY to config)
        api_key = getattr(settings, "ALPHA_VANTAGE_API_KEY", None) or ""
        
        async with httpx.AsyncClient() as session:
            # Determine country based on ticker
            country = "IN" if ticker.endswith(".NS") or any(ind in ticker for ind in ["RELIANCE", "TCS", "HDFCBANK", "INFY"]) else "US"
            
            # Fetch fundamentals
            fundamentals = await fetch_overview(ticker, api_key, session, country=country)
            
            if "Error" in fundamentals:
                logger.warning(f"Fundamentals fetch error for {ticker}: {fundamentals.get('Error')}")
                return {"fundamentals_data": fundamentals, "error": fundamentals.get("Error")}
            
            logger.info(f"bs for {ticker}")
            return {"fundamentals_data": fundamentals}
            
    except Exception as e:
        logger.error(f"Error in fundamentals_node for {ticker}: {e}")
        return {"fundamentals_data": None, "error": f"Fundamentals fetch failed: {str(e)}"}

