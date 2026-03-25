"""
Price data fetching node for LangGraph
"""
import httpx
import logging
from typing import Dict, Any
from tools.price_service import fetch_stooq_daily, compute_price_features

logger = logging.getLogger(__name__)


async def price_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Fetch and compute price data for the ticker
    
    Args:
        state: Graph state containing 'ticker'
        
    Returns:
        Updated state with 'price_data'
    """
    ticker = state.get("ticker")
    if not ticker:
        logger.error("No ticker found in state for price node")
        return {"price_data": None, "error": "No ticker provided"}
    
    try:
        async with httpx.AsyncClient(timeout=30.0) as session:
            # Fetch price data
            rows = await fetch_stooq_daily(ticker, session)
            
            if not rows or len(rows) == 0:
                logger.warning(f"No price data returned for {ticker}")
                return {
                    "price_data": {
                        "error": f"No price data available for {ticker}. The ticker may be invalid or the data source is unavailable."
                    },
                    "error": f"No price data available for {ticker}"
                }
            
            # Compute price features
            price_features = await compute_price_features(rows)
            
            if "error" in price_features:
                logger.warning(f"Price data computation error for {ticker}: {price_features.get('error')}")
                return {
                    "price_data": {
                        "error": price_features.get("error", "Failed to compute price features")
                    },
                    "error": price_features.get("error")
                }
            
            # Validate that we have actual price data
            if not price_features or price_features.get("current_price") is None:
                logger.warning(f"Price features missing current_price for {ticker}")
                return {
                    "price_data": {
                        "error": f"Incomplete price data for {ticker}. Please verify the ticker symbol."
                    },
                    "error": f"Incomplete price data for {ticker}"
                }
            
            logger.info(f"Successfully fetched price data for {ticker}")
            return {"price_data": price_features}
            
    except httpx.TimeoutException:
        logger.error(f"Timeout fetching price data for {ticker}")
        return {
            "price_data": {
                "error": f"Timeout while fetching price data for {ticker}. Please try again later."
            },
            "error": f"Timeout fetching price data for {ticker}"
        }
    except Exception as e:
        logger.error(f"Error in price_node for {ticker}: {e}", exc_info=True)
        return {
            "price_data": {
                "error": f"Failed to fetch price data for {ticker}: {str(e)}"
            },
            "error": f"Price fetch failed: {str(e)}"
        }

