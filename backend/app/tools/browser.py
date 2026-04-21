"""Playwright browser tool for web scraping."""
import asyncio
from typing import Optional

from app.tools.registry import BaseTool


class PlaywrightBrowserTool(BaseTool):
    """Tool for scraping web pages using Playwright."""
    
    name = "playwright_browser"
    description = "Scrape web pages and extract clean text content"
    
    async def scrape(self, url: str) -> str:
        """
        Scrape a web page and return cleaned text content.
        
        Args:
            url: URL to scrape
            
        Returns:
            Cleaned text content from the page
        """
        try:
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()
                
                try:
                    await page.goto(url, timeout=15000, wait_until="domcontentloaded")
                    
                    await page.evaluate("""
                        () => {
                            const selectors = ['script', 'style', 'nav', 'footer', 'header', 'aside', 'iframe'];
                            selectors.forEach(selector => {
                                document.querySelectorAll(selector).forEach(el => el.remove());
                            });
                        }
                    """)
                    
                    content = await page.evaluate("() => document.body.innerText")
                    
                    content = content.strip()
                    if len(content) > 4000:
                        content = content[:4000] + "..."
                    
                    print(f"[Browser] Scraped {len(content)} chars from {url}")
                    return content
                    
                finally:
                    await browser.close()
                    
        except ImportError:
            print("[Browser] Playwright not installed, returning mock content")
            return f"Mock scraped content from {url}. In production, this would contain the actual page content."
            
        except asyncio.TimeoutError:
            print(f"[Browser] Timeout scraping {url}")
            return f"Timeout while scraping {url}"
            
        except Exception as e:
            print(f"[Browser] Error scraping {url}: {e}")
            return f"Error scraping {url}: {str(e)}"
