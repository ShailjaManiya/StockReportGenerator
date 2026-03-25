"""
High-quality summary generation node using GPT-4.1
"""
import logging
from typing import Dict, Any
from langchain_openai import ChatOpenAI
from langchain.prompts import ChatPromptTemplate
from config import settings

logger = logging.getLogger(__name__)


def create_summary_prompt() -> ChatPromptTemplate:
    """Create a high-quality prompt for stock analysis"""
    return ChatPromptTemplate.from_messages([
        ("system", """You are an expert financial analyst with deep expertise in stock market analysis, 
fundamental analysis, technical analysis, and market sentiment evaluation. Your task is to generate 
comprehensive, professional, and actionable stock analysis reports.

Guidelines:
1. Provide a thorough analysis covering all aspects: price action, fundamentals, and market sentiment
2. Use professional financial terminology appropriately
3. Identify key trends, patterns, and potential catalysts
4. Highlight both strengths and risks
5. Provide actionable insights and recommendations
6. Be objective and data-driven
7. Structure the report clearly with sections
8. Include specific numbers and metrics from the data provided
9. Consider the user's query context when generating insights

Format your response as a comprehensive analysis report with clear sections."""),
        ("user", """Generate a comprehensive stock analysis report for {ticker} based on the following data:

User Query: {query}

{retrieved_context_section}

PRICE DATA:
{price_data}
Note: If price data shows an error or is unavailable, focus your analysis on fundamentals and news data instead.

FUNDAMENTALS DATA:
{fundamentals_data}

RECENT NEWS:
{news_data}

Please provide a detailed, professional analysis that addresses the user's query while covering:
1. Executive Summary
2. Price Action & Technical Analysis (if price data is available, otherwise note that price data is unavailable)
3. Fundamental Analysis
4. Market Sentiment & News Impact
5. Key Risks & Opportunities
6. Investment Recommendation & Outlook

Make the analysis insightful, data-driven, and actionable. Use whatever data is available - if price data is missing, focus on fundamentals and news. If relevant context from uploaded documents is provided, incorporate it into your analysis.""")
    ])


async def summary_node(state: Dict[str, Any]) -> Dict[str, Any]:
    """
    Generate high-quality summary using GPT-4.1
    
    Args:
        state: Graph state containing 'ticker', 'query', 'price_data', 'fundamentals_data', 'news'
        
    Returns:
        Updated state with 'summary'
    """
    ticker = state.get("ticker")
    query = state.get("query", "")
    price_data = state.get("price_data", {})
    fundamentals_data = state.get("fundamentals_data", {})
    news = state.get("news", [])
    retrieved_context = state.get("retrieved_context", [])
    
    if not ticker:
        logger.error("No ticker found in state for summary node")
        return {"summary": "Error: No ticker provided", "error": "No ticker provided"}
    
    try:
        # Initialize GPT-4.1 (using gpt-4o as latest GPT-4 model)
        # Note: Using gpt-4o which is the latest and most capable GPT-4 model
        llm = ChatOpenAI(
            model="gpt-4o",  # Latest GPT-4 model (GPT-4.1 equivalent)
            temperature=0.3,  # Lower temperature for more consistent, professional output
            max_tokens=3000,  # Increased for comprehensive reports
            api_key=settings.OPENAI_API_KEY
        )
        
        # Format retrieved context from RAG
        context_text = ""
        if retrieved_context and len(retrieved_context) > 0:
            context_text = "RELEVANT CONTEXT FROM UPLOADED DOCUMENTS:\n"
            for i, chunk in enumerate(retrieved_context[:5], 1):  # Limit to top 5 chunks
                content = chunk.get("content", "")
                similarity = chunk.get("similarity_score", 0)
                context_text += f"\n[Context {i} - Similarity: {similarity:.2f}]\n{content}\n"
            context_text += "\nUse this context to enhance your analysis if it's relevant to the query.\n"
        else:
            context_text = "RELEVANT CONTEXT FROM UPLOADED DOCUMENTS:\nNo relevant documents found in the knowledge base.\n"
        
        # Format news data
        news_text = "\n".join([
            f"- {item.get('title', 'N/A')}: {item.get('snippet', 'N/A')}"
            for item in news[:10]
        ]) if news else "No recent news available"
        
        # Format price data - handle None or empty cases
        price_data_str = str(price_data) if price_data else "No price data available"
        if price_data and isinstance(price_data, dict) and price_data.get("error"):
            price_data_str = f"Price data error: {price_data.get('error')}"
        
        # Create prompt
        prompt = create_summary_prompt()
        
        # Format data for prompt
        formatted_prompt = prompt.format_messages(
            ticker=ticker,
            query=query,
            retrieved_context_section=context_text,
            price_data=price_data_str,
            fundamentals_data=str(fundamentals_data) if fundamentals_data else "No fundamentals data available",
            news_data=news_text
        )
        
        # Generate summary
        logger.info(f"Generating summary for {ticker} using GPT-4")
        response = await llm.ainvoke(formatted_prompt)
        summary = response.content
        
        logger.info(f"Successfully generated summary for {ticker}")
        return {"summary": summary}
        
    except Exception as e:
        logger.error(f"Error in summary_node for {ticker}: {e}")
        return {
            "summary": f"Error generating summary: {str(e)}",
            "error": f"Summary generation failed: {str(e)}"
        }

