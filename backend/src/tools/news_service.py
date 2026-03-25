from typing import List, Dict, Any
import httpx

SERPER_ENDPOINT = "https://google.serper.dev/news"

def get_news_query_for_ticker(ticker: str) -> str:
    """Generate appropriate news search query based on ticker type."""
    ticker = ticker.upper().strip()
    
    # Indian stocks - add India/NSE context for better results
    if ticker.endswith('.NS') or ticker in ['RELIANCE', 'TCS', 'HDFCBANK', 'INFY', 'ICICIBANK']:
        base_ticker = ticker.replace('.NS', '')
        return f"{base_ticker} stock India NSE earnings news"
    
    # US stocks
    return f"{ticker} stock earnings news"

async def serper_news(query: str, api_key: str, session: httpx.AsyncClient) -> List[Dict[str, Any]]:
    # If query looks like a ticker, enhance it for better news results
    if len(query.split()) == 1 and query.isupper():
        query = get_news_query_for_ticker(query)
    
    headers = {"X-API-KEY": api_key, "Content-Type": "application/json"}
    
    # Adjust locale for Indian stocks
    locale = "in" if any(term in query.lower() for term in ["india", "nse", "bse"]) else "us"
    payload = {"q": query, "gl": locale, "hl": "en"}
    
    r = await session.post(SERPER_ENDPOINT, headers=headers, json=payload, timeout=30)
    r.raise_for_status()
    data = r.json()
    return data.get("news", [])
