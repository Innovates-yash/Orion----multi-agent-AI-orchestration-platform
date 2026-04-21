"""Tavily web search tool."""
import os
from dataclasses import dataclass
from typing import List, Optional

from app.tools.registry import BaseTool


@dataclass
class SearchResult:
    """Search result from Tavily."""
    
    title: str
    url: str
    content: str
    score: float


class TavilySearchTool(BaseTool):
    """Tool for web search using Tavily API."""
    
    name = "tavily_search"
    description = "Search the web for information using Tavily"
    
    def __init__(self):
        """Initialize Tavily search tool."""
        self.api_key = os.getenv("TAVILY_API_KEY")
    
    async def search(self, query: str, max_results: int = 5) -> List[SearchResult]:
        """
        Search the web using Tavily.
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            
        Returns:
            List of search results
        """
        if not self.api_key:
            print(f"[TavilySearch] No API key, returning mock results for: {query}")
            return [
                SearchResult(
                    title=f"Mock result for: {query}",
                    url="https://example.com",
                    content=f"This is mock content for the search query: {query}. In production, this would contain real search results from Tavily.",
                    score=0.95
                )
            ]
        
        try:
            from tavily import TavilyClient
            
            client = TavilyClient(api_key=self.api_key)
            response = client.search(query, max_results=max_results)
            
            results = []
            for item in response.get("results", []):
                results.append(SearchResult(
                    title=item.get("title", ""),
                    url=item.get("url", ""),
                    content=item.get("content", ""),
                    score=item.get("score", 0.0)
                ))
            
            print(f"[TavilySearch] Found {len(results)} results for: {query}")
            return results
            
        except ImportError:
            print("[TavilySearch] Tavily package not installed, using mock results")
            return [
                SearchResult(
                    title=f"Mock result for: {query}",
                    url="https://example.com",
                    content=f"Mock content for: {query}",
                    score=0.95
                )
            ]
        except Exception as e:
            print(f"[TavilySearch] Error: {e}, returning empty results")
            return []
