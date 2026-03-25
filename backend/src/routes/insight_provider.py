"""
Insight provider routes for stock analysis
"""
from fastapi import APIRouter, HTTPException, status, Depends, Header, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging
import uuid
from datetime import datetime

from models.insight import InsightRequest, InsightResponse, InsightData, PriceData, FundamentalsData, NewsItem, InsightInDB
from graph.insight_graph import run_insight_analysis
from server import get_database
from utils.auth import get_current_user_from_token
from utils.rate_limiter import get_analyze_rate_limit, get_default_rate_limit

logger = logging.getLogger(__name__)
insight_provider_router = APIRouter()
security = HTTPBearer(auto_error=False)


@insight_provider_router.post("/analyze", response_model=InsightResponse, status_code=status.HTTP_200_OK)
@get_analyze_rate_limit()
async def analyze_stock(
    request: Request,
    insight_request: InsightRequest,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    """
    Generate comprehensive stock insight analysis
    
    This endpoint:
    1. Extracts/validates ticker from query
    2. Fetches price data with technical analysis
    3. Fetches fundamentals data
    4. Fetches recent news
    5. Generates high-quality AI-powered analysis report using GPT-4.1
    
    Example query: "What is the view on RELIANCE stock?"
    """
    try:
        logger.info(f"Received insight request: query='{insight_request.query}', ticker='{insight_request.ticker}'")
        
        # Run the LangGraph analysis pipeline
        result = await run_insight_analysis(
            query=insight_request.query,
            ticker=insight_request.ticker
        )
        
        # Check for errors
        # if result.get("error"):
        #     raise HTTPException(
        #         status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        #         detail=result.get("error")
        #     )
        
        # Extract data
        ticker = result.get("ticker", insight_request.ticker or "UNKNOWN")
        price_data = result.get("price_data", {})
        fundamentals_data = result.get("fundamentals_data", {})
        news = result.get("news", [])
        summary = result.get("summary", "Analysis could not be generated")
        
        # Validate that we have at least a summary
        if not summary:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Analysis summary could not be generated"
            )
        
        # Format response
        # Convert price_data to PriceData model - handle missing or error cases gracefully
        # Check if price_data has an error or is None/empty
        price_data_available = (
            price_data and 
            isinstance(price_data, dict) and 
            not price_data.get("error") and
            price_data.get("current_price") is not None and
            price_data.get("current_price") != 0.0
        )
        
        # Try to extract current price from fundamentals if price data is unavailable
        current_price_from_fundamentals = None
        if not price_data_available and fundamentals_data:
            # Check if fundamentals has CurrentPrice field (from screener.in)
            current_price_str = fundamentals_data.get("CurrentPrice")
            if current_price_str:
                try:
                    # Clean and parse price string (e.g., "₹ 1,568" -> 1568.0)
                    price_clean = str(current_price_str).replace("₹", "").replace(",", "").replace("$", "").strip()
                    current_price_from_fundamentals = float(price_clean)
                except (ValueError, TypeError):
                    pass
        
        if price_data_available:
            # Use actual price data
            price_model = PriceData(
                current_price=price_data.get("current_price", 0.0),
                daily_return_pct=price_data.get("daily_return_pct", 0.0),
                ytd_return_pct=price_data.get("ytd_return_pct", 0.0),
                volatility_annualized=price_data.get("volatility_annualized", 0.0),
                moving_averages=price_data.get("moving_averages", {}),
                technical_levels=price_data.get("technical_levels", {}),
                volume_profile=price_data.get("volume_profile", {}),
                trend_signals=price_data.get("trend_signals", {})
            )
        elif current_price_from_fundamentals:
            # Use price from fundamentals data
            logger.info(f"Using current price from fundamentals for {ticker}: {current_price_from_fundamentals}")
            price_model = PriceData(
                current_price=current_price_from_fundamentals,
                daily_return_pct=0.0,  # Not available from fundamentals
                ytd_return_pct=0.0,
                volatility_annualized=0.0,
                moving_averages={},
                technical_levels={},
                volume_profile={},
                trend_signals={}
            )
        else:
            # Create default PriceData model with zeros/empty values when price data is unavailable
            logger.warning(f"Price data unavailable for {ticker}, using default values")
            price_model = PriceData(
                current_price=0.0,
                daily_return_pct=0.0,
                ytd_return_pct=0.0,
                volatility_annualized=0.0,
                moving_averages={},
                technical_levels={},
                volume_profile={},
                trend_signals={}
            )
        
        # Convert fundamentals_data to FundamentalsData model
        # Handle both flat structure (Alpha Vantage) and nested structure (Screener.in)
        try:
            # Check if fundamentals_data is None or empty
            if not fundamentals_data:
                logger.warning(f"Fundamentals data is empty for {ticker}, using defaults")
                fundamentals_model = FundamentalsData(
                    symbol=ticker,
                    name=ticker,
                    sector=None,
                    exchange=None,
                    currency=None,
                    country=None,
                    market_cap=None,
                    pe_ratio=None,
                    book_value=None,
                    dividend_yield=None,
                    beta=None
                )
            else:
                # Extract symbol - handle nested or flat structure
                symbol = fundamentals_data.get("Symbol") or ticker
                
                # Extract name - handle nested structure from Screener.in
                name = fundamentals_data.get("Name")
                if not name and isinstance(fundamentals_data, dict):
                    # Try to extract from nested structure
                    company_info = fundamentals_data.get("company_info", {})
                    if company_info:
                        name = company_info.get("company_name", ticker)
                        if "|" in name:
                            name = name.split("|")[0].strip()
                    if not name:
                        name = ticker
                
                # Extract other fields - use direct get or None
                # Extract extended fields from screener.in data
                current_price = fundamentals_data.get("CurrentPrice")
                latest_eps = fundamentals_data.get("LatestEPS")
                latest_net_profit = fundamentals_data.get("LatestNetProfit")
                latest_sales = fundamentals_data.get("LatestSales")
                ttm_net_profit = fundamentals_data.get("TTMNetProfit")
                ttm_sales = fundamentals_data.get("TTMSales")
                roce = fundamentals_data.get("ROCE")
                
                # Get raw financial data if available - this contains all the detailed tables
                raw_financial_data = fundamentals_data.get("RawData")
                # If RawData is not in the converted format, check if fundamentals_data itself has the nested structure
                if not raw_financial_data and isinstance(fundamentals_data, dict):
                    # Check if it's already the nested structure from screener.in
                    if "company_info" in fundamentals_data or "quarterly_results" in fundamentals_data:
                        raw_financial_data = fundamentals_data
                
                fundamentals_model = FundamentalsData(
                    symbol=symbol,
                    name=name or ticker,
                    sector=fundamentals_data.get("Sector"),
                    exchange=fundamentals_data.get("Exchange"),
                    currency=fundamentals_data.get("Currency"),
                    country=fundamentals_data.get("Country"),
                    market_cap=fundamentals_data.get("MarketCapitalization") or "N/A",
                    pe_ratio=fundamentals_data.get("PERatio") or "N/A",
                    book_value=fundamentals_data.get("BookValue") or "N/A",
                    dividend_yield=fundamentals_data.get("DividendYield") or "N/A",
                    beta=fundamentals_data.get("Beta") or "N/A",
                    current_price=current_price,
                    latest_eps=latest_eps,
                    latest_net_profit=latest_net_profit,
                    latest_sales=latest_sales,
                    ttm_net_profit=ttm_net_profit,
                    ttm_sales=ttm_sales,
                    roce=roce,
                    raw_financial_data=raw_financial_data
                )
        except Exception as e:
            logger.error(f"Error creating FundamentalsData model for {ticker}: {e}", exc_info=True)
            # Create a minimal valid model to avoid breaking the response
            fundamentals_model = FundamentalsData(
                symbol=ticker,
                name=ticker,
                sector=None,
                exchange=None,
                currency=None,
                country=None,
                market_cap=None,
                pe_ratio=None,
                book_value=None,
                dividend_yield=None,
                beta=None
            )
        
        # Convert news to NewsItem models - handle empty or None news
        news_items = []
        if news and isinstance(news, list):
            for item in news:
                if isinstance(item, dict):
                    try:
                        news_items.append(NewsItem(
                            title=item.get("title", ""),
                            snippet=item.get("snippet", ""),
                            link=item.get("link"),
                            source=item.get("source"),
                            date=item.get("date")
                        ))
                    except Exception as e:
                        logger.warning(f"Error creating NewsItem: {e}, skipping item")
                        continue
        
        # Create insight data - wrap in try-catch to handle any model validation errors
        try:
            insight_data = InsightData(
                ticker=ticker,
                price_data=price_model,
                fundamentals_data=fundamentals_model,
                news=news_items
            )
        except Exception as e:
            logger.error(f"Error creating InsightData model: {e}", exc_info=True)
            # If model creation fails, try with minimal data
            try:
                # Create minimal valid models
                minimal_price = PriceData(
                    current_price=0.0,
                    daily_return_pct=0.0,
                    ytd_return_pct=0.0,
                    volatility_annualized=0.0,
                    moving_averages={},
                    technical_levels={},
                    volume_profile={},
                    trend_signals={}
                )
                minimal_fundamentals = FundamentalsData(
                    symbol=ticker,
                    name=ticker,
                    sector=None,
                    exchange=None,
                    currency=None,
                    country=None,
                    market_cap=None,
                    pe_ratio=None,
                    book_value=None,
                    dividend_yield=None,
                    beta=None
                )
                insight_data = InsightData(
                    ticker=ticker,
                    price_data=minimal_price,
                    fundamentals_data=minimal_fundamentals,
                    news=news_items if news_items else []
                )
            except Exception as e2:
                logger.error(f"Error creating minimal InsightData: {e2}", exc_info=True)
                raise HTTPException(
                    status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                    detail=f"Failed to format response data: {str(e2)}"
                )
        
        # Create response
        try:
            response = InsightResponse(
                ticker=ticker,
                query=insight_request.query,
                summary=summary,
                data=insight_data,
                ai_model="gpt-4o"  # Using latest GPT-4 model (GPT-4.1 equivalent)
            )
        except Exception as e:
            logger.error(f"Error creating InsightResponse: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to create response: {str(e)}"
            )
        
        logger.info(f"Successfully generated insight for {ticker}")
        
        # Save insight to database
        try:
            # Try to get user from token if authenticated
            user_id = None
            if credentials:
                try:
                    user_id = await get_current_user_from_token(credentials.credentials)
                except Exception:
                    pass
            
            insight_id = str(uuid.uuid4())
            insight_doc = InsightInDB(
                id=insight_id,
                user_id=user_id,
                ticker=ticker,
                query=insight_request.query,
                summary=summary,
                data=insight_data.model_dump(),
                generated_at=response.generated_at,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                ai_model=response.ai_model
            )
            
            db = get_database()
            await db.insights.insert_one(insight_doc.model_dump(by_alias=True, exclude_none=True))
            
            # Add ID to response
            response.id = insight_id
            logger.info(f"Saved insight {insight_id} to database for user {user_id or 'anonymous'}")
        except Exception as e:
            logger.warning(f"Failed to save insight to database: {e}")
            # Don't fail the request if saving fails
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in analyze_stock: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate stock insight: {str(e)}"
        )


@insight_provider_router.get("/insights", status_code=status.HTTP_200_OK)
@get_default_rate_limit()
async def list_insights(
    request: Request,
    skip: int = 0,
    limit: int = 50,
    ticker: Optional[str] = None,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
):
    """
    List saved insights
    
    Optional filters:
    - ticker: Filter by ticker symbol
    - skip/limit: Pagination
    """
    try:
        db = get_database()
        query = {}
        
        # Filter by ticker if provided
        if ticker:
            query["ticker"] = ticker.upper()
        
        # Filter by user if authenticated
        user_id = None
        if credentials:
            try:
                user_id = await get_current_user_from_token(credentials.credentials)
                if user_id:
                    query["user_id"] = user_id
            except Exception:
                pass
        
        # Fetch insights
        cursor = db.insights.find(query).skip(skip).limit(limit).sort("created_at", -1)
        insights = await cursor.to_list(length=limit)
        
        # Convert to response format
        result = []
        for insight in insights:
            try:
                # Convert data dict back to InsightData
                insight_data = InsightData(**insight["data"])
                result.append({
                    "id": insight.get("id"),
                    "ticker": insight.get("ticker"),
                    "query": insight.get("query"),
                    "summary": insight.get("summary"),
                    "data": insight_data.model_dump(),
                    "generated_at": insight.get("generated_at").isoformat() if insight.get("generated_at") else None,
                    "created_at": insight.get("created_at").isoformat() if insight.get("created_at") else None,
                    "ai_model": insight.get("ai_model", insight.get("model_used", "gpt-4o"))  # Support both old and new field names
                })
            except Exception as e:
                logger.warning(f"Error converting insight {insight.get('id')}: {e}, skipping")
                continue
        
        return result
        
    except Exception as e:
        logger.error(f"Error listing insights: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list insights: {str(e)}"
        )


@insight_provider_router.get("/insights/{insight_id}", status_code=status.HTTP_200_OK)
@get_default_rate_limit()
async def get_insight(request: Request, insight_id: str):
    """Get a specific insight by ID"""
    try:
        db = get_database()
        insight = await db.insights.find_one({"id": insight_id})
        
        if not insight:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Insight not found"
            )
        
        # Convert to response format
        try:
            insight_data = InsightData(**insight["data"])
            return {
                "id": insight.get("id"),
                "ticker": insight.get("ticker"),
                "query": insight.get("query"),
                "summary": insight.get("summary"),
                "data": insight_data.model_dump(),
                "generated_at": insight.get("generated_at").isoformat() if insight.get("generated_at") else None,
                "created_at": insight.get("created_at").isoformat() if insight.get("created_at") else None,
                "ai_model": insight.get("ai_model", insight.get("model_used", "gpt-4o"))  # Support both old and new field names
            }
        except Exception as e:
            logger.error(f"Error converting insight data: {e}", exc_info=True)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Failed to convert insight data: {str(e)}"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting insight: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get insight: {str(e)}"
        )


@insight_provider_router.delete("/insights/{insight_id}", status_code=status.HTTP_200_OK)
@get_default_rate_limit()
async def delete_insight(request: Request, insight_id: str):
    """Delete a specific insight by ID"""
    try:
        db = get_database()
        result = await db.insights.delete_one({"id": insight_id})
        
        if result.deleted_count == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Insight not found"
            )
        
        return {"message": "Insight deleted successfully", "id": insight_id}
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting insight: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete insight: {str(e)}"
        )


@insight_provider_router.get("/health")
async def health_check():
    """Health check for insight provider"""
    return {"status": "healthy", "service": "insight_provider"}
