"""
Models for stock insight generation
"""
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime


class InsightRequest(BaseModel):
    """Request model for stock insight generation"""
    query: str = Field(..., description="User query about the stock")
    ticker: Optional[str] = Field(None, description="Stock ticker symbol (optional, will be extracted from query if not provided)")


class PriceData(BaseModel):
    """Price data model"""
    current_price: float
    daily_return_pct: float
    ytd_return_pct: float
    volatility_annualized: float
    moving_averages: Dict[str, float]
    technical_levels: Dict[str, float]
    volume_profile: Dict[str, Any]
    trend_signals: Dict[str, str]


class FundamentalsData(BaseModel):
    """Fundamentals data model"""
    symbol: str
    name: str
    sector: Optional[str] = None
    exchange: Optional[str] = None
    currency: Optional[str] = None
    country: Optional[str] = None
    market_cap: Optional[str] = None
    pe_ratio: Optional[str] = None
    book_value: Optional[str] = None
    dividend_yield: Optional[str] = None
    beta: Optional[str] = None
    # Extended data from screener.in
    current_price: Optional[str] = None
    latest_eps: Optional[str] = None
    latest_net_profit: Optional[str] = None
    latest_sales: Optional[str] = None
    ttm_net_profit: Optional[str] = None
    ttm_sales: Optional[str] = None
    roce: Optional[str] = None
    # Full raw data for detailed display
    raw_financial_data: Optional[Dict[str, Any]] = None


class NewsItem(BaseModel):
    """News item model"""
    title: str
    snippet: str
    link: Optional[str] = None
    source: Optional[str] = None
    date: Optional[str] = None


class InsightData(BaseModel):
    """Complete insight data model"""
    ticker: str
    price_data: PriceData
    fundamentals_data: FundamentalsData
    news: List[NewsItem]


class InsightResponse(BaseModel):
    """Response model for stock insight"""
    ticker: str
    query: str
    summary: str = Field(..., description="High-quality AI-generated stock analysis report")
    data: InsightData
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    ai_model: str = Field(default="gpt-4.1", description="AI model used for analysis")
    id: Optional[str] = None  # ID if saved to database


class InsightInDB(BaseModel):
    """Insight stored in database"""
    id: Optional[str] = None
    user_id: Optional[str] = None  # User who generated the insight
    ticker: str
    query: str
    summary: str
    data: Dict[str, Any]  # Full InsightData as dict
    generated_at: datetime = Field(default_factory=datetime.utcnow)
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
    ai_model: str = Field(default="gpt-4o", description="AI model used for analysis")
    
    model_config = {"populate_by_name": True}

