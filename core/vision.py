"""
MAPLA AI - Vision System (computer "eyes")

Provides:
- Full / partial screenshot capture
- OCR text extraction (Tesseract or EasyOCR)
- Active window detection
- Screen context analysis
- Action verification
- Element location
"""

from __future__ import annotations

import asyncio
import time
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Optional

from utils.helpers import logger, print_info

if TYPE_CHECKING:
    from config import MaplaConfig

# ---------------------------------------------------------------------------
# Lazy imports - these may not be installed on every system
# ---------------------------------------------------------------------------
_pil = None
_pyautogui = None
_cv2 = None
_pytesseract = None
_easyocr_reader = None


def _lazy_pil():
    global _pil
    if _pil is None:
        from PIL import Image
        _pil = Image
    return _pil


def _lazy_pyautogui():
    global _pyautogui
    if _pyautogui is None:
        import pyautogui
        _pyautogui = pyautogui
    return _pyautogui


def _lazy_cv2():
    global _cv2
    if _cv2 is None:
        import cv2
        _cv2 = cv2
    return _cv2


def _lazy_pytesseract():
    global _pytesseract
    if _pytesseract is None:
        import pytesseract as pt
        _pytesseract = pt
        # ============= FIX: ADD TESSERACT PATH HERE =============
        try:
            # Set Tesseract path for Windows
            import os
            tesseract_path = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
            if os.path.exists(tesseract_path):
                _pytesseract.pytesseract.tesseract_cmd = tesseract_path
                logger.info(f"Tesseract path set to: {tesseract_path}")
            else:
                logger.warning(f"Tesseract not found at: {tesseract_path}")
        except Exception as e:
            logger.warning(f"Could not set Tesseract path: {e}")
        # ========================================================
    return _pytesseract


def _lazy_easyocr():
    global _easyocr_reader
    if _easyocr_reader is None:
        import easyocr
        _easyocr_reader = easyocr.Reader(["en"], gpu=False)
    return _easyocr_reader


# ---------------------------------------------------------------------------
# win32gui helper (graceful when missing)
# ---------------------------------------------------------------------------
def _get_active_window_info() -> dict[str, str]:
    """Return active window title and rect. Safe on non-Windows."""
    info: dict[str, str] = {"title": "unknown", "rect": "N/A", "maximized": "N/A"}
    try:
        import win32gui

        hwnd = win32gui.GetForegroundWindow()
        info["title"] = win32gui.GetWindowText(hwnd)
        info["rect"] = str(win32gui.GetWindowRect(hwnd))
        # Guard against missing IsZoomed
        if hasattr(win32gui, "IsZoomed"):
            info["maximized"] = str(win32gui.IsZoomed(hwnd))
        else:
            info["maximized"] = "Unknown"
    except Exception as exc:
        logger.debug("win32gui unavailable or error: %s", exc)
    return info


# ---------------------------------------------------------------------------
# VisionSystem
# ---------------------------------------------------------------------------
class VisionSystem:
    """First-class vision system for screen capture and OCR."""

    def __init__(self, config: "MaplaConfig") -> None:
        self._cfg = config
        self._enabled = config.enable_vision
        self._ocr_engine = config.ocr_engine
        self._save = config.save_screenshots
        self._cache: dict[str, str] = {}  # simple element text cache
        logger.info("VisionSystem init  enabled=%s  ocr=%s", self._enabled, self._ocr_engine)

    @property
    def enabled(self) -> bool:
        return self._enabled

    # ------------------------------------------------------------------
    # Screenshot capture
    # ------------------------------------------------------------------
    async def capture_screenshot(self, region: Optional[tuple[int, int, int, int]] = None) -> Optional[object]:
        """Capture a screenshot (full or partial). Returns a PIL Image."""
        if not self._enabled:
            return None
        try:
            pag = _lazy_pyautogui()
            img = await asyncio.to_thread(pag.screenshot, region=region)

            if self._save:
                from config import SCREENSHOTS_DIR
                ts = datetime.now().strftime("%Y%m%d_%H%M%S")
                path = SCREENSHOTS_DIR / f"screenshot_{ts}.png"
                await asyncio.to_thread(img.save, str(path))
                logger.info("Screenshot saved: %s", path)

            return img
        except Exception as exc:
            logger.exception("Screenshot capture failed")
            return None

    # ------------------------------------------------------------------
    # OCR
    # ------------------------------------------------------------------
    async def extract_text(self, image=None) -> str:
        """Run OCR on an image (or capture one first) and return extracted text."""
        if not self._enabled:
            return "[Vision disabled]"

        if image is None:
            image = await self.capture_screenshot()
            if image is None:
                return "[Could not capture screenshot]"

        try:
            if self._ocr_engine == "easyocr":
                return await self._ocr_easyocr(image)
            return await self._ocr_tesseract(image)
        except Exception as exc:
            logger.exception("OCR failed")
            return f"[OCR error: {exc}]"

    async def _ocr_tesseract(self, image) -> str:
        pt = _lazy_pytesseract()
        text = await asyncio.to_thread(pt.image_to_string, image)
        return text.strip()

    async def _ocr_easyocr(self, image) -> str:
        import numpy as np

        reader = _lazy_easyocr()
        arr = np.array(image)
        results = await asyncio.to_thread(reader.readtext, arr, detail=0)
        return "\n".join(results).strip()

    # ------------------------------------------------------------------
    # Composite helpers
    # ------------------------------------------------------------------
    async def capture_and_read(self) -> str:
        """Capture screen + OCR + active window info, return combined context."""
        window = _get_active_window_info()
        image = await self.capture_screenshot()
        text = await self.extract_text(image)

        context = (
            f"Active Window: {window['title']}\n"
            f"Window Rect: {window['rect']}\n"
            f"Maximized: {window['maximized']}\n"
            f"--- Screen Text (OCR) ---\n{text}"
        )
        return context

    async def find_text_on_screen(self, target: str) -> Optional[tuple[int, int]]:
        """
        Find *target* text on screen via OCR and return approximate (x, y)
        center coordinates.  Returns None if not found.
        """
        if not self._enabled:
            return None

        # Check cache first
        if target in self._cache:
            parts = self._cache[target].split(",")
            return int(parts[0]), int(parts[1])

        try:
            image = await self.capture_screenshot()
            if image is None:
                return None

            if self._ocr_engine == "easyocr":
                return await self._find_easyocr(image, target)
            return await self._find_tesseract(image, target)
        except Exception as exc:
            logger.exception("find_text_on_screen failed")
            return None

    async def _find_tesseract(self, image, target: str) -> Optional[tuple[int, int]]:
        pt = _lazy_pytesseract()
        data = await asyncio.to_thread(pt.image_to_data, image, output_type=pt.Output.DICT)
        for i, word in enumerate(data["text"]):
            if target.lower() in word.lower():
                x = data["left"][i] + data["width"][i] // 2
                y = data["top"][i] + data["height"][i] // 2
                self._cache[target] = f"{x},{y}"
                return x, y
        return None

    async def _find_easyocr(self, image, target: str) -> Optional[tuple[int, int]]:
        import numpy as np

        reader = _lazy_easyocr()
        arr = np.array(image)
        results = await asyncio.to_thread(reader.readtext, arr)
        for bbox, text, _conf in results:
            if target.lower() in text.lower():
                # bbox is [[x1,y1],[x2,y1],[x2,y2],[x1,y2]]
                cx = int((bbox[0][0] + bbox[2][0]) / 2)
                cy = int((bbox[0][1] + bbox[2][1]) / 2)
                self._cache[target] = f"{cx},{cy}"
                return cx, cy
        return None

    # ------------------------------------------------------------------
    # Verification
    # ------------------------------------------------------------------
    async def verify_action(self, expected_text: str, timeout: float = 3.0) -> bool:
        """Wait up to *timeout* seconds for *expected_text* to appear on screen."""
        if not self._enabled:
            return True  # assume success when vision is off

        deadline = time.time() + timeout
        while time.time() < deadline:
            text = await self.extract_text()
            if expected_text.lower() in text.lower():
                logger.info("Action verified: found '%s'", expected_text)
                return True
            await asyncio.sleep(0.5)

        logger.warning("Action verification timed out for '%s'", expected_text)
        return False

    # ------------------------------------------------------------------
    # Status / test
    # ------------------------------------------------------------------
    def print_status(self) -> None:
        from colorama import Fore, Style

        status = "ENABLED" if self._enabled else "DISABLED"
        color = Fore.GREEN if self._enabled else Fore.RED
        print(f"  Vision System : {color}{status}{Style.RESET_ALL}")
        print(f"  OCR Engine    : {self._ocr_engine}")
        print(f"  Cache entries : {len(self._cache)}")

    async def test(self) -> str:
        """Run a quick self-test of the vision subsystem."""
        if not self._enabled:
            return "Vision system is disabled. Enable it in your .env (ENABLE_VISION=true)."

        results: list[str] = []

        # Screenshot test
        img = await self.capture_screenshot()
        results.append(f"Screenshot: {'OK' if img else 'FAILED'}")

        # OCR test
        if img:
            text = await self.extract_text(img)
            word_count = len(text.split())
            results.append(f"OCR: extracted {word_count} words")

        # Window info
        win = _get_active_window_info()
        results.append(f"Active window: {win['title']}")

        return "Vision Test Results:\n  " + "\n  ".join(results)
    
    # Add to VisionSystem class

async def verify_action(self, expected: str, timeout: int = 5) -> bool:
    """Verify if expected text appears on screen"""
    start = time.time()
    while time.time() - start < timeout:
        text = await self.extract_text()
        if expected.lower() in text.lower():
            logger.info(f"✅ Verified: {expected}")
            return True
        await asyncio.sleep(0.5)
    
    logger.warning(f"❌ Verification failed: {expected}")
    return False

async def wait_for_element(self, element: str, timeout: int = 10) -> bool:
    """Wait for UI element to appear"""
    start = time.time()
    while time.time() - start < timeout:
        found = await self.find_text_on_screen(element)
        if found:
            return True
        await asyncio.sleep(0.5)
    return False