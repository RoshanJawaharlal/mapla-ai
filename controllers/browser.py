"""
MAPLA AI - Browser Controller
"""

import webbrowser
import asyncio

class BrowserController:
    def __init__(self, automator):
        self.automator = automator
    
    async def search_google(self, query: str):
        url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
        webbrowser.open(url)
        return {"action": "google_search", "query": query}
    
    async def search_youtube(self, query: str):
        url = f"https://www.youtube.com/results?search_query={query.replace(' ', '+')}"
        webbrowser.open(url)
        return {"action": "youtube_search", "query": query}
    
    async def open_url(self, url: str):
        webbrowser.open(url)
        return {"action": "open_url", "url": url}