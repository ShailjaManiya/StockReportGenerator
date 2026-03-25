import json
import re
import random
import asyncio
import requests
from concurrent.futures import ThreadPoolExecutor
from typing import Dict, List
from lxml import html

# Browser user agents for rotation
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:109.0) Gecko/20100101 Firefox/121.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
]


def _clean_cell(text: str) -> str:
    """Clean and normalize cell text."""
    if text is None:
        return ""
    t = re.sub(r"\s+", " ", text).strip()
    return t.rstrip("+")


def _parse_number(value: str) -> str:
    """Clean and normalize numeric values while preserving original format."""
    if not value:
        return ""
    cleaned = re.sub(r"\s+", " ", value).strip()
    return cleaned


def parse_html_table(table_element) -> Dict[str, any]:
    """Parse HTML table using lxml and return clean structure.
    
    Result format: {"headers": [...], "data": {metric_name: [values...]}}
    """
    # Extract headers (time periods)
    headers = []
    thead = table_element.xpath('.//thead//th')
    if thead:
        headers = [_clean_cell(th.text_content()) for th in thead if _clean_cell(th.text_content())]
    
    # If no proper headers found, try first row
    if not headers:
        first_row = table_element.xpath('.//tr[1]')
        if first_row:
            cells = first_row[0].xpath('.//th | .//td')
            headers = [_clean_cell(cell.text_content()) for cell in cells[1:] if _clean_cell(cell.text_content())]
    
    # Parse data rows
    data_map: Dict[str, List[str]] = {}
    body_rows = table_element.xpath('.//tbody//tr | .//tr[position()>1]')
    
    for tr in body_rows:
        # Get row label (first cell)
        label_cells = tr.xpath('.//th[1] | .//td[1]')
        if not label_cells:
            continue
            
        label = _clean_cell(label_cells[0].text_content())
        if not label or label in ["", " "]:
            continue
            
        # Get data values (remaining cells)
        value_cells = tr.xpath('.//td[position()>1] | .//th[position()>1]')
        values = []
        
        for cell in value_cells:
            values.append(_parse_number(cell.text_content()))
        
        # Ensure values align with headers
        if headers and len(values) > len(headers):
            values = values[:len(headers)]
        elif headers and len(values) < len(headers):
            values.extend([""] * (len(headers) - len(values)))
            
        if label and values:
            data_map[label] = values
    
    return {
        "headers": headers,
        "data": data_map,
        "period_count": len(headers)
    }


def _extract_company_info_requests(tree) -> dict:
    """Extract company name, current price and basic info using lxml."""
    company_info = {}
    
    # Company name from title
    title_elements = tree.xpath('//title')
    if title_elements:
        title = title_elements[0].text_content().strip()
        if title:
            company_info["company_name"] = title.split(" -")[0].strip()
    
    # Extract current price - look for ₹ symbol first (most reliable)
    current_price = None
    
    # Method 1: Look for ₹ symbol in text (most reliable for current price)
    all_text = tree.xpath('//text()')
    for text in all_text:
        text = _clean_cell(text)
        if text.startswith('₹') and len(text) > 2:
            # Check if it looks like a reasonable stock price (not market cap or other large numbers)
            price_match = re.search(r'₹\s*([0-9,]+\.?[0-9]*)', text)
            if price_match:
                price_value = price_match.group(1).replace(',', '')
                # Stock prices are typically under 100,000
                try:
                    if float(price_value) < 100000:  
                        current_price = text
                        break
                except ValueError:
                    continue
    
    # Method 2: If no ₹ found, try specific price selectors
    if not current_price:
        # Look for price in company header/top section
        price_elements = tree.xpath('//div[contains(@class, "company")]//span[@class="number"]/text()')
        for price_text in price_elements:
            cleaned = _clean_cell(price_text)
            try:
                # Look for reasonable stock price range
                price_val = float(cleaned.replace(',', ''))
                if 1 <= price_val <= 50000:  # Reasonable stock price range
                    current_price = f"₹ {cleaned}"
                    break
            except ValueError:
                continue
    
    # Method 3: Look for the first reasonable number that could be a stock price
    if not current_price:
        number_elements = tree.xpath('//span[@class="number"]/text()')
        for num_text in number_elements:
            cleaned = _clean_cell(num_text)
            try:
                price_val = float(cleaned.replace(',', ''))
                if 1 <= price_val <= 50000:  # Reasonable stock price range
                    current_price = f"₹ {cleaned}"
                    break
            except ValueError:
                continue
    
    if current_price:
        company_info["current_price"] = current_price
    
    return company_info


def _fetch_screener_data_requests(symbol: str, consolidated: bool, sections: List[str]) -> Dict:
    """Fetch data using requests and lxml instead of Scrapy."""
    
    try:
        # Build URL
        
        # suffix = "consolidated/" if consolidated else ""
        suffix = ""
        url = f"https://www.screener.in/company/{symbol}/{suffix}"
        print(f"Fetching URL: {url}")
        
        # Set up headers
        headers = {
            'User-Agent': random.choice(USER_AGENTS),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        }
        
        # Make request
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        # Parse HTML
        tree = html.fromstring(response.content)
        
        # Extract company info
        company_info = _extract_company_info_requests(tree)
        company_info["symbol"] = symbol
        
        results = {"company_info": company_info}
        
        # Section mapping
        section_mapping = {
            "quarterly": "quarters",
            "profit_loss": "profit-loss", 
            "balance_sheet": "balance-sheet",
            "ratios": "ratios",
            "shareholding": "shareholding"
        }
        
        # Extract each requested section
        for section_name in sections:
            if section_name not in section_mapping:
                results[section_name] = {"headers": [], "data": {}, "period_count": 0}
                continue
                
            anchor_id = section_mapping[section_name]
            
            # Find tables in the section
            tables = tree.xpath(f'//section[@id="{anchor_id}"]//table')
            
            if tables:
                parsed_table = parse_html_table(tables[0])
                results[section_name] = parsed_table
            else:
                results[section_name] = {"headers": [], "data": {}, "period_count": 0}
        
        return results
        
    except requests.RequestException as e:
        return {"error": f"HTTP request failed: {str(e)}"}
    except Exception as e:
        return {"error": f"Parsing failed: {str(e)}"}


async def fetch_company_financials(symbol: str, *, consolidated: bool = False, sections: List[str] | None = None) -> Dict:
    """Fetch Screener.in financial data for a company symbol using requests.

    Args:
        symbol: Ticker symbol (e.g., VEDL)
        consolidated: If True fetch consolidated view instead of standalone.
        sections: Optional subset of section names to limit scraping.

    Returns:
        Production-ready JSON structure with financial data.
    """
    if sections is None:
        sections = ['quarterly', 'profit_loss', 'balance_sheet', 'ratios', 'shareholding']
    
    # Run requests-based scraping in executor to avoid blocking
    loop = asyncio.get_event_loop()
    with ThreadPoolExecutor(max_workers=1) as executor:
        try:
            results = await loop.run_in_executor(
                executor, 
                _fetch_screener_data_requests, 
                symbol, 
                consolidated, 
                sections
            )
        except Exception as e:
            results = {"error": f"Executor failed: {str(e)}"}
    
    # Post-process to create production-ready structure
    company_info = results.get("company_info", {})
    
    # Extract key metrics from company info
    key_metrics = {}
    if "current_price" in company_info:
        key_metrics["current_price"] = company_info["current_price"]
    
    production_data = {
        "company_info": company_info,
        "key_metrics": key_metrics,
        "quarterly_results": results.get("quarterly", {"headers": [], "data": {}, "period_count": 0}),
        "profit_loss": results.get("profit_loss", {"headers": [], "data": {}, "period_count": 0}),
        "balance_sheet": results.get("balance_sheet", {"headers": [], "data": {}, "period_count": 0}),
        "ratios": results.get("ratios", {"headers": [], "data": {}, "period_count": 0}),
        "shareholding": results.get("shareholding", {"headers": [], "data": {}, "period_count": 0}),
        "meta": {
            "symbol": symbol.upper(),
            "view_type": "consolidated" if consolidated else "standalone",
            "scraped_at": "2025-08-14",
            "status": "error" if "error" in results else "success"
        }
    }
    
    print(f"Production data: {production_data}")
    
    if "error" in results:
        production_data["meta"]["error"] = results["error"]
    
    return production_data
