"""
Ticker resolution node - extracts ticker from query
"""
import re
import logging
from typing import Dict, Any
from tools.ticker_resolver_service import _heuristic_candidates, _dedupe

logger = logging.getLogger(__name__)


async def ticker_resolver_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Resolve ticker from query or use provided ticker
    
    Args:
        state: Graph state containing 'query' and optionally 'ticker'
        
    Returns:
        Updated state with 'ticker'
    """
    query = state.get("query", "")
    provided_ticker = state.get("ticker")
    
    # If ticker is already provided, use it
    if provided_ticker:
        logger.info(f"Using provided ticker: {provided_ticker}")
        return {"ticker": provided_ticker.upper().strip()}
    
    # Extract ticker from query using heuristic
    try:
        candidates = _heuristic_candidates(query)
        candidates = _dedupe(candidates)
        
        if candidates:
            # Use the first candidate (most likely ticker)
            ticker = candidates[0]
            logger.info(f"Resolved ticker '{ticker}' from query: {query}")
            return {"ticker": ticker}
        else:
            # Try to find ticker patterns in query
            # Look for patterns like "AAPL", "RELIANCE", etc.
            ticker_pattern = re.compile(r'\b([A-Z]{2,5})\b')
            matches = ticker_pattern.findall(query.upper())
            
            # Filter out common words
            stop_words = {"THE", "AND", "FOR", "WITH", "FROM", "THIS", "THAT", "STOCK", "SHARES"}
            potential_tickers = [m for m in matches if m not in stop_words]
            
            if potential_tickers:
                ticker = potential_tickers[0]
                logger.info(f"Extracted ticker '{ticker}' from query: {query}")
                return {"ticker": ticker}
            else:
                logger.warning(f"Could not resolve ticker from query: {query}")
                return {"ticker": None, "error": "Could not extract ticker from query"}
                
    except Exception as e:
        logger.error(f"Error in ticker_resolver_node: {e}")
        return {"ticker": None, "error": f"Ticker resolution failed: {str(e)}"}

