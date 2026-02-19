"""
MAPLA AI - Automator (Windows desktop automation)

Performs real actions on the user's laptop:
- Open applications and websites
- Type text with natural delays
- Create and edit files
- Search Google / YouTube
- Execute OS-level commands
- Verify actions with the Vision system
"""

from __future__ import annotations

import asyncio
import os
import re
import subprocess
import sys
import time
import webbrowser
from pathlib import Path
from typing import TYPE_CHECKING, Optional
from urllib.parse import quote_plus

from utils.helpers import logger, sanitize_filename

if TYPE_CHECKING:
    from config import MaplaConfig
    from core.vision import VisionSystem

# ---------------------------------------------------------------------------
# App command map (Windows)
# ---------------------------------------------------------------------------
_APP_COMMANDS: dict[str, str] = {
    "chrome": "start chrome",
    "google chrome": "start chrome",
    "firefox": "start firefox",
    "edge": "start msedge",
    "notepad": "start notepad",
    "calculator": "start calc",
    "calc": "start calc",
    "cmd": "start cmd",
    "command prompt": "start cmd",
    "powershell": "start powershell",
    "explorer": "start explorer",
    "file explorer": "start explorer",
    "task manager": "start taskmgr",
    "paint": "start mspaint",
    "word": "start winword",
    "excel": "start excel",
    "vscode": "start code",
    "vs code": "start code",
}


class Automator:
    """Windows desktop automation with optional visual verification."""

    def __init__(self, config: "MaplaConfig", vision: "VisionSystem") -> None:
        self._cfg = config
        self._vision = vision
        self._typing_delay = config.typing_delay
        logger.info("Automator initialised")

    # ------------------------------------------------------------------
    # High-level actions
    # ------------------------------------------------------------------

    async def run_command(self, cmd: str) -> str:
        """Execute a shell command using ``os.system`` (Windows-safe)."""
        logger.info("Running command: %s", cmd)
        try:
            await asyncio.to_thread(os.system, cmd)
            await asyncio.sleep(1)  # give the app a moment to launch

            # Verify with vision if enabled
            if self._vision.enabled:
                app_name = cmd.replace("start ", "").strip()
                verified = await self._vision.verify_action(app_name, timeout=3.0)
                if verified:
                    return f"Successfully opened {app_name}."
                return f"Command executed ({cmd}), but could not visually verify."

            return f"Command executed: {cmd}"
        except Exception as exc:
            logger.exception("run_command failed")
            return f"Failed to run command '{cmd}': {exc}"

    async def open_app(self, app_name: str) -> str:
        """Open a known application by name."""
        key = app_name.lower().strip()
        cmd = _APP_COMMANDS.get(key)
        if cmd:
            return await self.run_command(cmd)
        # Try generic start
        return await self.run_command(f"start {key}")

    async def open_website(self, url: str) -> str:
        """Open a URL in the default browser."""
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        logger.info("Opening website: %s", url)
        try:
            await asyncio.to_thread(webbrowser.open, url)
            return f"Opened {url} in your default browser."
        except Exception as exc:
            logger.exception("open_website failed")
            return f"Failed to open {url}: {exc}"

    async def search_google(self, query: str) -> str:
        """Search Google for *query*."""
        url = f"https://www.google.com/search?q={quote_plus(query)}"
        return await self.open_website(url)

    async def search_youtube(self, query: str) -> str:
        """Search YouTube for *query*."""
        url = f"https://www.youtube.com/results?search_query={quote_plus(query)}"
        return await self.open_website(url)

    async def type_text(self, text: str) -> str:
        """Type *text* at the current cursor position with natural delays."""
        logger.info("Typing text: %s...", text[:40])
        try:
            import pyautogui

            await asyncio.sleep(0.3)
            for char in text:
                await asyncio.to_thread(pyautogui.write, char, interval=0)
                await asyncio.sleep(self._typing_delay)
            return f"Typed: '{text}'"
        except Exception as exc:
            # Fallback: clipboard paste
            try:
                import pyperclip

                pyperclip.copy(text)
                import pyautogui

                await asyncio.to_thread(pyautogui.hotkey, "ctrl", "v")
                return f"Pasted (fallback): '{text}'"
            except Exception as inner:
                logger.exception("type_text failed completely")
                return f"Failed to type text: {inner}"

    async def create_file(self, instruction: str) -> str:
        """
        Create a new file based on the user's instruction.
        Extracts a filename from the text or generates one.
        Does NOT open the file in an editor unless asked.
        """
        # Try to extract a filename
        match = re.search(r"(?:named?|called?)\s+['\"]?([a-zA-Z0-9_\-. ]+)['\"]?", instruction, re.I)
        if match:
            filename = sanitize_filename(match.group(1).strip())
        else:
            from datetime import datetime

            filename = f"mapla_file_{datetime.now():%Y%m%d_%H%M%S}.txt"

        # Ensure extension
        if "." not in filename:
            filename += ".txt"

        desktop = Path.home() / "Desktop"
        path = desktop / filename if desktop.exists() else Path.cwd() / filename

        try:
            path.write_text("", encoding="utf-8")
            logger.info("Created file: %s", path)
            return f"Created file: {path}"
        except Exception as exc:
            logger.exception("create_file failed")
            return f"Failed to create file: {exc}"

    async def write_to_file(self, filepath: str, content: str) -> str:
        """Write *content* to the given file path."""
        try:
            p = Path(filepath)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(content, encoding="utf-8")
            logger.info("Wrote %d chars to %s", len(content), p)
            return f"Wrote content to {p}"
        except Exception as exc:
            logger.exception("write_to_file failed")
            return f"Failed to write file: {exc}"

    async def click_at(self, x: int, y: int) -> str:
        """Click at screen coordinates (*x*, *y*)."""
        try:
            import pyautogui

            await asyncio.to_thread(pyautogui.click, x, y)
            return f"Clicked at ({x}, {y})"
        except Exception as exc:
            return f"Click failed: {exc}"

    async def click_on_text(self, text: str) -> str:
        """Find *text* on screen via vision OCR and click its center."""
        coords = await self._vision.find_text_on_screen(text)
        if coords:
            return await self.click_at(*coords)
        return f"Could not find '{text}' on screen."

    async def hotkey(self, *keys: str) -> str:
        """Press a keyboard shortcut."""
        try:
            import pyautogui

            await asyncio.to_thread(pyautogui.hotkey, *keys)
            return f"Pressed hotkey: {'+'.join(keys)}"
        except Exception as exc:
            return f"Hotkey failed: {exc}"

    # ------------------------------------------------------------------
    # Generic execute (fallback)
    # ------------------------------------------------------------------
    async def execute(self, instruction: str) -> str:
        """
        Try to interpret a free-form instruction as an action.
        Falls back to telling the brain it couldn't handle the request.
        """
        lower = instruction.lower()

        # URL detection
        url_match = re.search(r"(https?://[^\s]+)", instruction)
        if url_match:
            return await self.open_website(url_match.group(1))

        # App opening
        for app_key in _APP_COMMANDS:
            if app_key in lower:
                return await self.open_app(app_key)

        # Website shortcuts
        website_shortcuts = {
            "google": "https://www.google.com",
            "youtube": "https://www.youtube.com",
            "github": "https://github.com",
            "twitter": "https://twitter.com",
            "reddit": "https://www.reddit.com",
        }
        for site, url in website_shortcuts.items():
            if site in lower and ("open" in lower or "go to" in lower):
                return await self.open_website(url)

        return f"[Automator] Could not determine an action from: '{instruction[:80]}'"
# Add to Automator class

async def execute_safe(self, action: dict, retries: int = 3) -> dict:
    """Execute with retries and verification"""
    
    for attempt in range(retries):
        try:
            if action["type"] == "open_app":
                result = await self.open_app(action["target"])
            elif action["type"] == "type":
                result = await self.type_text(action["content"])
            else:
                result = await self.execute(action["description"])
            
            # Verify if needed
            if action.get("verify"):
                verified = await self.vision.verify_action(action["verify"])
                if verified:
                    return {**result, "verified": True}
            
            return result
            
        except Exception as e:
            logger.warning(f"Attempt {attempt+1} failed: {e}")
            await asyncio.sleep(1)
    
    return {"error": f"Failed after {retries} attempts"}