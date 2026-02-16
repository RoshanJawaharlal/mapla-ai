"""
MAPLA AI - Centralized Configuration with Validation
"""

import os
import sys
from pathlib import Path
from dataclasses import dataclass, field
from typing import Optional

from dotenv import load_dotenv

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SCREENSHOTS_DIR = DATA_DIR / "screenshots"
LOGS_DIR = DATA_DIR / "logs"
TEMP_DIR = DATA_DIR / "temp"


def _ensure_dirs() -> None:
    """Create required data directories if they don't exist."""
    for d in (DATA_DIR, SCREENSHOTS_DIR, LOGS_DIR, TEMP_DIR):
        d.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------------
# Configuration dataclass
# ---------------------------------------------------------------------------
@dataclass
class MaplaConfig:
    # API keys
    groq_api_key: str = ""
    openrouter_api_key: str = ""

    # Models
    groq_model: str = "llama-3.3-70b-versatile"
    world_ai_analysis: str = "deepseek/deepseek-chat"
    world_ai_code: str = "qwen/qwen-2.5-coder-32b-instruct"
    world_ai_explanation: str = "mistralai/mistral-large-2411"

    # Vision
    enable_vision: bool = True
    ocr_engine: str = "pytesseract"  # "pytesseract" or "easyocr"
    save_screenshots: bool = False

    # Runtime
    max_retries: int = 3
    request_timeout: int = 30
    typing_delay: float = 0.04  # seconds between keystrokes
    command_history_limit: int = 100

    # Derived / internal
    openrouter_base_url: str = field(default="https://openrouter.ai/api/v1", init=False)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------
    def validate(self) -> list[str]:
        """Return a list of validation error messages (empty == valid)."""
        errors: list[str] = []
        if not self.groq_api_key:
            errors.append("GROQ_API_KEY is missing. Set it in your .env file.")
        if not self.openrouter_api_key:
            errors.append("OPENROUTER_API_KEY is missing. Set it in your .env file.")
        if self.ocr_engine not in ("pytesseract", "easyocr"):
            errors.append(f"OCR_ENGINE must be 'pytesseract' or 'easyocr', got '{self.ocr_engine}'.")
        return errors

    def print_status(self) -> None:
        """Print a human-readable status summary."""
        from colorama import Fore, Style

        print(f"\n{Fore.CYAN}=== MAPLA AI Configuration ==={Style.RESET_ALL}")
        print(f"  Groq API Key     : {'***' + self.groq_api_key[-4:] if self.groq_api_key else 'NOT SET'}")
        print(f"  OpenRouter Key   : {'***' + self.openrouter_api_key[-4:] if self.openrouter_api_key else 'NOT SET'}")
        print(f"  Groq Model       : {self.groq_model}")
        print(f"  Analysis AI      : {self.world_ai_analysis}")
        print(f"  Code AI          : {self.world_ai_code}")
        print(f"  Explanation AI   : {self.world_ai_explanation}")
        print(f"  Vision Enabled   : {self.enable_vision}")
        print(f"  OCR Engine       : {self.ocr_engine}")
        print(f"  Save Screenshots : {self.save_screenshots}")
        print(f"{Fore.CYAN}==============================={Style.RESET_ALL}\n")


# ---------------------------------------------------------------------------
# Loader
# ---------------------------------------------------------------------------
def load_config(env_path: Optional[str] = None) -> MaplaConfig:
    """Load configuration from environment / .env file and validate."""
    load_dotenv(env_path or (BASE_DIR / ".env"))
    _ensure_dirs()

    cfg = MaplaConfig(
        groq_api_key=os.getenv("GROQ_API_KEY", ""),
        openrouter_api_key=os.getenv("OPENROUTER_API_KEY", ""),
        groq_model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
        world_ai_analysis=os.getenv("WORLD_AI_ANALYSIS", "deepseek/deepseek-chat"),
        world_ai_code=os.getenv("WORLD_AI_CODE", "qwen/qwen-2.5-coder-32b-instruct"),
        world_ai_explanation=os.getenv("WORLD_AI_EXPLANATION", "mistralai/mistral-large-2411"),
        enable_vision=os.getenv("ENABLE_VISION", "true").lower() == "true",
        ocr_engine=os.getenv("OCR_ENGINE", "pytesseract").lower(),
        save_screenshots=os.getenv("SAVE_SCREENSHOTS", "false").lower() == "true",
    )

    errors = cfg.validate()
    if errors:
        from colorama import Fore, Style

        print(f"\n{Fore.RED}Configuration errors:{Style.RESET_ALL}")
        for e in errors:
            print(f"  - {e}")
        print(f"\n{Fore.YELLOW}Hint: Copy .env.example to .env and fill in your API keys.{Style.RESET_ALL}\n")
        sys.exit(1)

    return cfg
