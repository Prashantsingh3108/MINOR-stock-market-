# Step 1: Environment + tools (Tavily + Finnhub + scraper)
import os
from datetime import date, datetime, timedelta

import finnhub
import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain.tools import tool
from tavily import TavilyClient

load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
finnhub_client = finnhub.Client(api_key=os.getenv("FINHUB_API_KEY"))


def _ts(unix_time) -> str:
    try:
        return datetime.fromtimestamp(unix_time).strftime("%Y-%m-%d %H:%M")
    except Exception:
        return "n/a"

# Create tools.py
# ---------- Tavily: web news ----------
@tool
def web_search(query: str) -> str:
    """Search the web for the latest stock market news and analysis on a topic.
    Returns titles, URLs, publish dates and snippets."""
    try:
        results = tavily.search(
            query=query, topic="news", days=3, max_results=5
        )
    except Exception as e:
        return f"Web search failed: {e}"

    out = []
    for r in results.get("results", []):
        out.append(
            f"Title: {r['title']}\n"
            f"URL: {r['url']}\n"
            f"Published: {r.get('published_date', 'n/a')}\n"
            f"Snippet: {r['content'][:300]}\n"
        )
    return "\n----\n".join(out) or "No results found."


# ---------- Finnhub: market data ----------
@tool
def symbol_lookup(company_name: str) -> str:
    """Find the stock ticker symbol for a company name (e.g. 'Apple' -> AAPL)."""
    try:
        res = finnhub_client.symbol_lookup(company_name)
    except Exception as e:
        return f"Symbol lookup failed: {e}"
    items = res.get("result", [])[:5]
    if not items:
        return "No matching symbol found."
    return "\n".join(f"{i['symbol']} - {i['description']} ({i['type']})" for i in items)


@tool
def get_stock_quote(symbol: str) -> str:
    """Get the current price, daily change, high, low and previous close for a ticker like AAPL."""
    try:
        q = finnhub_client.quote(symbol.upper())
    except Exception as e:
        return f"Quote failed: {e}"
    if not q or q.get("c") in (0, None):
        return f"No quote data for '{symbol}'. Check the ticker symbol."
    return (
        f"{symbol.upper()} | Price: {q['c']} | Change: {q['d']} ({q['dp']}%) | "
        f"Open: {q['o']} | High: {q['h']} | Low: {q['l']} | Prev close: {q['pc']} | "
        f"Time: {_ts(q.get('t'))}"
    )


@tool
def get_company_news(symbol: str) -> str:
    """Get the latest news headlines (last 7 days) for a specific company ticker like TSLA."""
    try:
        today = date.today()
        news = finnhub_client.company_news(
            symbol.upper(),
            _from=(today - timedelta(days=7)).isoformat(),
            to=today.isoformat(),
        )
    except Exception as e:
        return f"Company news failed: {e}"
    if not news:
        return f"No recent news for {symbol}."
    return "\n----\n".join(
        f"Headline: {n['headline']}\nSource: {n['source']}\nDate: {_ts(n['datetime'])}\n"
        f"URL: {n['url']}\nSummary: {n['summary'][:250]}"
        for n in news[:6]
    )


@tool
def get_market_news(category: str = "general") -> str:
    """Get general market news headlines. Category: general, forex, crypto or merger."""
    try:
        news = finnhub_client.general_news(category, min_id=0)
    except Exception as e:
        return f"Market news failed: {e}"
    if not news:
        return "No market news available."
    return "\n----\n".join(
        f"Headline: {n['headline']}\nSource: {n['source']}\nDate: {_ts(n['datetime'])}\n"
        f"URL: {n['url']}\nSummary: {n['summary'][:250]}"
        for n in news[:8]
    )


# ---------- Scraper ----------
@tool
def scrape_url(url: str) -> str:
    """Scrape and return clean text content from a URL for deeper reading."""
    try:
        resp = requests.get(url, timeout=8, headers={"User-Agent": "Mozilla/5.0"})
        soup = BeautifulSoup(resp.text, "html.parser")
        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        return soup.get_text(separator=" ", strip=True)[:3000]
    except Exception as e:
        return f"Could not scrape URL: {e}"



if __name__ == "__main__":
    print(get_stock_quote.invoke("AAPL"))