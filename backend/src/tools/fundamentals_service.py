from typing import Dict, Any, List
import httpx
import json
import re
import asyncio 
from .fundamental_service import fetch_company_financials

ALPHA_VANTAGE_BASE = "https://www.alphavantage.co/query"

INDIAN_TO_ALPHA_VANTAGE = {
    "RELIANCE": "RELIANCE.BSE",
    "TCS": "TCS.BSE", 
    "HDFCBANK": "HDFCBANK.BSE",
    "INFY": "INFY.BSE",
    "ICICIBANK": "ICICIBANK.BSE"
}

def normalize_ticker_for_fundamentals(ticker: str, country: str = "IN") -> str:
    """Convert ticker for fundamentals API - try BSE format for Indian stocks."""
    ticker = ticker.upper().strip()
    
    # If country is explicitly India (IN), prioritize Indian exchange formats
    if country == "IN":
        # Remove .NS suffix if present and check for Indian mapping
        if ticker.endswith('.NS'):
            base_ticker = ticker[:-3]
            if base_ticker in INDIAN_TO_ALPHA_VANTAGE:
                return INDIAN_TO_ALPHA_VANTAGE[base_ticker]
            return f"{base_ticker}"
        
        # Check direct mapping for Indian stocks
        if ticker in INDIAN_TO_ALPHA_VANTAGE:
            return INDIAN_TO_ALPHA_VANTAGE[ticker]
        
        # For Indian country, default to BSE format
        return f"{ticker}"
    
    # For US stocks or default
    if ticker.endswith('.NS'):
        base_ticker = ticker[:-3]
        if base_ticker in INDIAN_TO_ALPHA_VANTAGE:
            return INDIAN_TO_ALPHA_VANTAGE[base_ticker]
        return f"{base_ticker}.BSE"
    
    # Check direct mapping
    if ticker in INDIAN_TO_ALPHA_VANTAGE:
        return INDIAN_TO_ALPHA_VANTAGE[ticker]
    
    # Default to US format
    return ticker

async def fetch_overview(ticker: str, api_key: str, session: httpx.AsyncClient, country: str = "IN") -> Dict[str, Any]:
    normalized_ticker = normalize_ticker_for_fundamentals(ticker, country)
    
    try:
        # For Indian stocks, prioritize custom Indian data fetching
        if country == "IN" or ticker.endswith('.NS') or ticker in INDIAN_TO_ALPHA_VANTAGE:
            try:
                # Remove .NS suffix for processing
                screener_ticker = ticker.replace('.NS', '') if ticker.endswith('.NS') else ticker
                indian_data = await fetch_company_financials(screener_ticker)
                
                # Convert Indian data to Alpha Vantage-like format
                # Handle nested structure from screener.in
                if indian_data and not indian_data.get("error"):
                    # Extract from nested structure
                    company_info = indian_data.get("company_info", {})
                    key_metrics = indian_data.get("key_metrics", {})
                    meta = indian_data.get("meta", {})
                    
                    # Get company name - extract from company_name field
                    company_name = company_info.get("company_name", f"{ticker} Limited")
                    if "|" in company_name:
                        # Extract just the company name part before the pipe
                        company_name = company_name.split("|")[0].strip()
                    if not company_name:
                        company_name = f"{ticker} Limited"
                    
                    # Get current price from key_metrics or company_info
                    current_price_str = key_metrics.get("current_price") or company_info.get("current_price", "")
                    # Clean price string (remove currency symbols)
                    current_price_clean = current_price_str.replace("₹", "").replace(",", "").strip() if current_price_str else ""
                    
                    # Get symbol from meta or company_info
                    symbol = meta.get("symbol") or company_info.get("symbol") or ticker
                    
                    # Extract financial metrics from quarterly_results if available
                    quarterly = indian_data.get("quarterly_results", {})
                    quarterly_data = quarterly.get("data", {}) if quarterly else {}
                    
                    # Get latest EPS if available
                    eps_list = quarterly_data.get("EPS in Rs", [])
                    latest_eps = eps_list[-1] if eps_list else "N/A"
                    
                    # Get latest Net Profit
                    net_profit_list = quarterly_data.get("Net Profit ", [])
                    latest_net_profit = net_profit_list[-1] if net_profit_list else "N/A"
                    
                    # Get latest Sales
                    sales_list = quarterly_data.get("Sales ", [])
                    latest_sales = sales_list[-1] if sales_list else "N/A"
                    
                    # Extract from profit_loss for annual data
                    profit_loss = indian_data.get("profit_loss", {})
                    profit_loss_data = profit_loss.get("data", {}) if profit_loss else {}
                    
                    # Get TTM (Trailing Twelve Months) data
                    ttm_net_profit = profit_loss_data.get("Net Profit ", [])[-1] if profit_loss_data.get("Net Profit ") else "N/A"
                    ttm_sales = profit_loss_data.get("Sales ", [])[-1] if profit_loss_data.get("Sales ") else "N/A"
                    
                    # Extract ratios
                    ratios = indian_data.get("ratios", {})
                    ratios_data = ratios.get("data", {}) if ratios else {}
                    roce_list = ratios_data.get("ROCE %", [])
                    latest_roce = roce_list[-1] if roce_list else "N/A"
                    
                    return {
                        "Symbol": symbol,
                        "Name": company_name,
                        "Description": f"Indian company listed on NSE/BSE with ticker {ticker}",
                        "Exchange": "NSE",
                        "Currency": "INR",
                        "Country": "India",
                        "Sector": "Listed Indian Company",  # Screener doesn't provide sector in this structure
                        "MarketCapitalization": "N/A",  # Not directly available in screener data
                        "PERatio": "N/A",  # Can be calculated but not directly available
                        "BookValue": "N/A",
                        "DividendYield": "N/A",
                        "52WeekHigh": "N/A",
                        "52WeekLow": "N/A",
                        "Beta": "N/A",
                        "CurrentPrice": current_price_clean,
                        "LatestEPS": latest_eps,
                        "LatestNetProfit": latest_net_profit,
                        "LatestSales": latest_sales,
                        "TTMNetProfit": ttm_net_profit,
                        "TTMSales": ttm_sales,
                        "ROCE": latest_roce,
                        "Source": "Screener.in",
                        "RawData": indian_data  # Include full nested data structure for frontend display
                    }
            except Exception as e:
                print(f"Indian stock data fetch failed for {ticker}: {e}")
                # Fall through to Alpha Vantage or mock data
        
        # Try Alpha Vantage for both US and Indian stocks as fallback
        params = {"function": "OVERVIEW", "symbol": normalized_ticker, "apikey": api_key}
        r = await session.get(ALPHA_VANTAGE_BASE, params=params, timeout=30)
        r.raise_for_status()
        data = r.json()
        
        # If Alpha Vantage has data, return it
        if data and not data.get("Note") and data.get("Symbol"):
            return data
        
        # If no data from either source, return mock fundamentals based on country
        if country == "IN" or ticker.endswith('.NS') or ticker in INDIAN_TO_ALPHA_VANTAGE:
            return {
                "Symbol": ticker,
                "Name": f"{ticker} Limited",
                "Exchange": "NSE",
                "Currency": "INR",
                "Country": "India",
                "Sector": "Technology/Financial Services",
                "Note": f"Limited fundamental data available for Indian stock {ticker}"
            }
        else:
            return {
                "Symbol": ticker,
                "Name": f"{ticker} Inc",
                "Exchange": "NASDAQ/NYSE",
                "Currency": "USD",
                "Country": "USA",
                "Note": f"Limited fundamental data available for US stock {ticker}"
            }
        
    except Exception as e:
        # Fallback based on country
        if country == "IN" or ticker.endswith('.NS') or ticker in INDIAN_TO_ALPHA_VANTAGE:
            return {
                "Symbol": ticker,
                "Name": f"{ticker} Limited", 
                "Exchange": "NSE",
                "Currency": "INR",
                "Country": "India",
                "Error": f"Fundamentals fetch failed: {str(e)}"
            }
        else:
            return {
                "Symbol": ticker,
                "Name": f"{ticker} Inc",
                "Exchange": "NASDAQ/NYSE", 
                "Currency": "USD",
                "Country": "USA",
                "Error": f"Fundamentals fetch failed: {str(e)}"
            }

async def fetch_income_statement(ticker: str, api_key: str, session: httpx.AsyncClient, country: str = "US") -> Dict[str, Any]:
    normalized_ticker = normalize_ticker_for_fundamentals(ticker, country)
    params = {"function": "INCOME_STATEMENT", "symbol": normalized_ticker, "apikey": api_key}
    r = await session.get(ALPHA_VANTAGE_BASE, params=params, timeout=30)
    r.raise_for_status()
    return r.json()
