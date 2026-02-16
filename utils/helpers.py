"""
MAPLA AI - Utility / helper functions.
"""

import json
import re
import time
import logging
from datetime import datetime
from pathlib import Path
from typing import Any

from colorama import Fore, Style

from config import LOGS_DIR

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
_log_file = LOGS_DIR / f"mapla_{datetime.now():%Y%m%d}.log"
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.FileHandler(_log_file, encoding="utf-8"),
        logging.StreamHandler(),
    ],
)
logger = logging.getLogger("mapla")


# ---------------------------------------------------------------------------
# Pretty printing
# ---------------------------------------------------------------------------
def print_header() -> None:
    header = rf"""
{Fore.CYAN}
 __  __    _    ____  _        _      _    ___
|  \/  |  / \  |  _ \| |      / \    / \  |_ _|
| |\/| | / _ \ | |_) | |     / _ \  / _ \  | |
| |  | |/ ___ \|  __/| |___ / ___ \/ ___ \ | |
|_|  |_/_/   \_\_|   |_____/_/   \_\_/  \_\___|
{Style.RESET_ALL}
{Fore.YELLOW}  Your AI-Powered Desktop Assistant{Style.RESET_ALL}
{Fore.GREEN}  Type 'help' for commands, 'exit' to quit.{Style.RESET_ALL}
"""
    print(header)


def print_response(text: str) -> None:
    """Print a formatted AI response."""
    print(f"\n{Fore.GREEN}MAPLA:{Style.RESET_ALL} {text}\n")


def print_error(text: str) -> None:
    """Print a formatted error message."""
    print(f"\n{Fore.RED}ERROR:{Style.RESET_ALL} {text}\n")


def print_info(text: str) -> None:
    """Print a formatted info message."""
    print(f"\n{Fore.YELLOW}INFO:{Style.RESET_ALL} {text}\n")


def print_debug(text: str) -> None:
    """Print a formatted debug message."""
    print(f"\n{Fore.MAGENTA}DEBUG:{Style.RESET_ALL} {text}\n")


# ---------------------------------------------------------------------------
# Timing decorator
# ---------------------------------------------------------------------------
def timed(func):
    """Decorator that logs execution time."""
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        start = time.perf_counter()
        result = func(*args, **kwargs)
        elapsed = time.perf_counter() - start
        logger.debug("%s took %.2fs", func.__name__, elapsed)
        return result
    wrapper.__name__ = func.__name__
    return wrapper


# ---------------------------------------------------------------------------
# Text utilities
# ---------------------------------------------------------------------------
def sanitize_filename(name: str) -> str:
    """Remove characters that aren't safe for Windows filenames."""
    name = re.sub(r'[<>:"/\\|?*]', "", name)
    name = name.strip(". ")
    return name[:200] if name else "untitled"


def truncate(text: str, max_len: int = 500) -> str:
    """Truncate text with an ellipsis if it exceeds *max_len*."""
    return text if len(text) <= max_len else text[: max_len - 3] + "..."


def extract_json(text: str) -> dict | None:
    """Try to extract a JSON object from a string (e.g., an LLM response)."""
    # Look for ```json ... ``` blocks first
    m = re.search(r"```json\s*(.*?)\s*```", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(1))
        except json.JSONDecodeError:
            pass
    # Then look for raw { ... }
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return None


# ---------------------------------------------------------------------------
# Command history
# ---------------------------------------------------------------------------
class CommandHistory:
    """Simple in-memory command history with optional persistence."""

    def __init__(self, limit: int = 100) -> None:
        self._items: list[dict[str, Any]] = []
        self._limit = limit

    def add(self, command: str, route: str, response: str) -> None:
        self._items.append(
            {
                "timestamp": datetime.now().isoformat(),
                "command": command,
                "route": route,
                "response": truncate(response, 300),
            }
        )
        if len(self._items) > self._limit:
            self._items = self._items[-self._limit :]

    def recent(self, n: int = 10) -> list[dict[str, Any]]:
        return self._items[-n:]

    def save(self, path: Path | None = None) -> None:
        path = path or (LOGS_DIR / "history.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self._items, f, indent=2, ensure_ascii=False)

    def load(self, path: Path | None = None) -> None:
        path = path or (LOGS_DIR / "history.json")
        if path.exists():
            with open(path, encoding="utf-8") as f:
                self._items = json.load(f)

    def __len__(self) -> int:
        return len(self._items)
