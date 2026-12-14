import os

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from langchain_core.tools import tool
from tavily import TavilyClient

load_dotenv()

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


@tool
def web_search(query: str) -> str:
    """Search the web on the provided query, reliable topics with the titles along with the URL from which more info can be fetched
    """

    results = tavily.search(
        query=query,
        max_results=3,
        topic="news",
        time_range="month",
        search_depth="basic",
        timeout=15,
    )

    out = []

    for r in results['results']:
        out.append(f"Title : {r['title']}\n URL : {r['url']}\n Date : {r.get('published_date', 'unknown')}\n content : {r['content'][:500]}\n")

    return "\n----\n".join(out)


@tool
def scrape_url(url: str) -> str:
    """Scrape and return clean text content from a given URL for deeper reading."""

    try:
        resp = requests.get(url, timeout=5, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()

        soup = BeautifulSoup(resp.text, "html.parser")

        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()

        return soup.get_text(separator=" ", strip=True)[:3000]

    except Exception as e:
        return f"Could not scrape URL: {str(e)}"
