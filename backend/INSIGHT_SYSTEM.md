# Stock Insight Analysis System

Production-ready LangGraph-based stock analysis system with GPT-4.1 powered comprehensive reports.

## Architecture

```
User Query → Ticker Resolver → Price Data → Fundamentals → News → GPT-4.1 Summary
```

## LangGraph Flow

1. **ticker_resolver** - Extracts/validates stock ticker from query
2. **fetch_price** - Fetches price data with technical analysis
3. **fetch_fundamentals** - Fetches company fundamentals
4. **fetch_news** - Fetches recent news and market sentiment
5. **generate_summary** - Generates comprehensive AI-powered analysis using GPT-4.1

## API Endpoint

### POST `/api/v1/data-insight/analyze`

**Request:**
```json
{
  "query": "What is the view on RELIANCE stock?",
  "ticker": "RELIANCE"  // Optional, will be extracted from query if not provided
}
```

**Response:**
```json
{
  "ticker": "RELIANCE",
  "query": "What is the view on RELIANCE stock?",
  "summary": "Comprehensive AI-generated analysis report...",
  "data": {
    "ticker": "RELIANCE",
    "price_data": {
      "current_price": 2450.50,
      "daily_return_pct": 1.2,
      "ytd_return_pct": 15.5,
      "volatility_annualized": 22.3,
      "moving_averages": {...},
      "technical_levels": {...},
      "volume_profile": {...},
      "trend_signals": {...}
    },
    "fundamentals_data": {
      "symbol": "RELIANCE",
      "name": "Reliance Industries Limited",
      "sector": "Energy",
      ...
    },
    "news": [
      {
        "title": "News title",
        "snippet": "News snippet",
        "link": "https://...",
        "source": "Source name",
        "date": "2024-01-01"
      }
    ]
  },
  "generated_at": "2024-01-01T00:00:00",
  "model_used": "gpt-4o"
}
```

## Features

### 1. Intelligent Ticker Resolution
- Extracts ticker from natural language queries
- Supports both explicit ticker input and query-based extraction
- Handles Indian stocks (NSE) and US stocks

### 2. Comprehensive Price Analysis
- Real-time price data
- Technical indicators (MA20, MA50, MA200)
- Volatility metrics
- Support/resistance levels
- Trend signals

### 3. Fundamental Analysis
- Company overview
- Financial metrics (P/E, Market Cap, etc.)
- Sector information
- Exchange details

### 4. Market Sentiment
- Recent news aggregation
- Top 10 relevant news items
- Market sentiment indicators

### 5. AI-Powered Summary (GPT-4.1)
- Executive Summary
- Price Action & Technical Analysis
- Fundamental Analysis
- Market Sentiment & News Impact
- Key Risks & Opportunities
- Investment Recommendation & Outlook

## Configuration

Add to `.env`:
```bash
OPENAI_API_KEY=your-openai-api-key
ALPHA_VANTAGE_API_KEY=your-alpha-vantage-api-key  # Optional
SERPER_API_KEY=your-serper-api-key  # Optional
```

## Production Features

- ✅ Async/await for non-blocking operations
- ✅ Comprehensive error handling
- ✅ Structured logging
- ✅ Type-safe models with Pydantic
- ✅ Production-ready LangGraph implementation
- ✅ GPT-4.1 (gpt-4o) for high-quality reports
- ✅ Modular node architecture
- ✅ State management with TypedDict

## Usage Example

```python
import requests

response = requests.post(
    "http://localhost:8000/api/v1/data-insight/analyze",
    json={
        "query": "What is the view on RELIANCE stock?",
        "ticker": "RELIANCE"  # Optional
    }
)

insight = response.json()
print(insight["summary"])  # Comprehensive analysis report
```

## Node Details

### ticker_resolver_node
- Extracts ticker from query using heuristics
- Validates ticker format
- Handles both provided and extracted tickers

### price_node
- Fetches historical price data
- Computes technical indicators
- Calculates volatility and trend signals

### fundamentals_node
- Fetches company fundamentals
- Supports Indian and US stocks
- Falls back gracefully if data unavailable

### news_node
- Fetches recent news using Serper API
- Filters top 10 relevant articles
- Enhances queries for better results

### summary_node
- Uses GPT-4.1 (gpt-4o) for analysis
- Generates comprehensive reports
- Includes all data sources in analysis
- Professional financial analyst style

## Error Handling

- Each node handles errors gracefully
- Missing data doesn't stop the pipeline
- Summary generation works with partial data
- Clear error messages in responses

## Performance

- All operations are async
- Parallel data fetching where possible
- Efficient state management
- Cached graph compilation

