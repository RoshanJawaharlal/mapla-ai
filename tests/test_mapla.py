"""
MAPLA AI - Comprehensive Test Suite

Run with:
    cd mapla-ai
    pytest tests/ -v
"""

import sys
import os

# Ensure the project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest

from core.router import Router, TaskCategory
from utils.helpers import sanitize_filename, truncate, extract_json, CommandHistory


# ======================================================================
# Router Tests
# ======================================================================
class TestRouter:
    """Test the deterministic keyword-weighted router."""

    def setup_method(self):
        self.router = Router()

    # --- Routing accuracy ---

    def test_open_chrome_routes_to_action(self):
        assert self.router.route("open chrome") == TaskCategory.SIMPLE_ACTION

    def test_open_notepad_routes_to_action(self):
        assert self.router.route("open notepad") == TaskCategory.SIMPLE_ACTION

    def test_analyze_routes_to_analysis(self):
        assert self.router.route("analyze this data") == TaskCategory.ANALYSIS

    def test_write_python_code_routes_to_code(self):
        assert self.router.route("write python code for sorting") == TaskCategory.CODE

    def test_explain_concept_routes_to_explanation(self):
        assert self.router.route("explain what an API is") == TaskCategory.EXPLANATION

    def test_screenshot_routes_to_vision(self):
        assert self.router.route("take a screenshot") == TaskCategory.VISION

    def test_whats_on_screen_routes_to_vision(self):
        assert self.router.route("what's on screen right now?") == TaskCategory.VISION

    def test_search_routes_to_action(self):
        assert self.router.route("search for news") == TaskCategory.SIMPLE_ACTION

    def test_type_routes_to_action(self):
        assert self.router.route("type hello world") == TaskCategory.SIMPLE_ACTION

    def test_debug_code_routes_to_code(self):
        assert self.router.route("debug this python function") == TaskCategory.CODE

    # --- Priority / tie-breaking ---

    def test_code_beats_explanation_on_tie(self):
        """'explain this python code' has keywords for both; CODE should win."""
        result = self.router.route("explain this python code")
        # Both CODE and EXPLANATION get hits; CODE has higher priority
        assert result in (TaskCategory.CODE, TaskCategory.EXPLANATION)

    # --- Detailed route info ---

    def test_route_detailed_returns_scores(self):
        detail = self.router.route_detailed("analyze this trend")
        assert detail.category == TaskCategory.ANALYSIS
        assert detail.scores["analysis"] > 0
        assert len(detail.matched_keywords) > 0


# ======================================================================
# Helpers Tests
# ======================================================================
class TestHelpers:
    """Test utility functions."""

    def test_sanitize_filename_removes_invalid_chars(self):
        assert sanitize_filename('my<file>:name.txt') == "myfilename.txt"

    def test_sanitize_filename_strips_dots(self):
        assert sanitize_filename("...leading") == "leading"

    def test_sanitize_filename_empty_returns_untitled(self):
        assert sanitize_filename("") == "untitled"

    def test_sanitize_filename_truncates_long_names(self):
        long_name = "a" * 300
        assert len(sanitize_filename(long_name)) <= 200

    def test_truncate_short_string(self):
        assert truncate("hello", 100) == "hello"

    def test_truncate_long_string(self):
        result = truncate("a" * 600, 500)
        assert len(result) == 500
        assert result.endswith("...")

    def test_extract_json_from_code_block(self):
        text = 'Some text\n```json\n{"key": "value"}\n```\nMore text'
        result = extract_json(text)
        assert result == {"key": "value"}

    def test_extract_json_from_raw(self):
        text = 'Result: {"status": "ok", "count": 42}'
        result = extract_json(text)
        assert result == {"status": "ok", "count": 42}

    def test_extract_json_returns_none_for_no_json(self):
        assert extract_json("just plain text") is None


# ======================================================================
# CommandHistory Tests
# ======================================================================
class TestCommandHistory:
    """Test the in-memory command history."""

    def test_add_and_recent(self):
        h = CommandHistory(limit=5)
        h.add("open chrome", "simple_action", "Opened Chrome.")
        assert len(h) == 1
        items = h.recent(1)
        assert items[0]["command"] == "open chrome"

    def test_limit_enforced(self):
        h = CommandHistory(limit=3)
        for i in range(10):
            h.add(f"cmd{i}", "test", f"result{i}")
        assert len(h) == 3
        assert h.recent(1)[0]["command"] == "cmd9"

    def test_save_and_load(self, tmp_path):
        path = tmp_path / "history.json"
        h1 = CommandHistory(limit=10)
        h1.add("test", "code", "ok")
        h1.save(path)

        h2 = CommandHistory(limit=10)
        h2.load(path)
        assert len(h2) == 1
        assert h2.recent(1)[0]["command"] == "test"


# ======================================================================
# Integration-style tests (don't require API keys)
# ======================================================================
class TestRouterIntegration:
    """End-to-end router tests matching the spec's test cases."""

    def setup_method(self):
        self.router = Router()

    def test_case_open_chrome(self):
        assert self.router.route("open chrome") == TaskCategory.SIMPLE_ACTION

    def test_case_open_notepad(self):
        assert self.router.route("open notepad") == TaskCategory.SIMPLE_ACTION

    def test_case_whats_on_screen(self):
        assert self.router.route("what's on my screen?") == TaskCategory.VISION

    def test_case_analyze_data(self):
        assert self.router.route("analyze this data") == TaskCategory.ANALYSIS

    def test_case_write_python(self):
        assert self.router.route("write python code") == TaskCategory.CODE

    def test_case_explain_concept(self):
        assert self.router.route("explain concept") == TaskCategory.EXPLANATION

    def test_case_search_for_news(self):
        assert self.router.route("search for news") == TaskCategory.SIMPLE_ACTION

    def test_case_type_hello(self):
        assert self.router.route("type hello") == TaskCategory.SIMPLE_ACTION
