"""
MAPLA AI - Deterministic Task Router

Routes user commands to the appropriate World AI or subsystem based on
weighted keyword matching.  Priority order when scores tie:
  CODE > VISION > ANALYSIS > EXPLANATION > SIMPLE_ACTION
"""

from __future__ import annotations

import re
from enum import Enum
from dataclasses import dataclass, field

from utils.helpers import logger


# ---------------------------------------------------------------------------
# Task categories
# ---------------------------------------------------------------------------
class TaskCategory(Enum):
    CODE = "code"
    VISION = "vision"
    ANALYSIS = "analysis"
    EXPLANATION = "explanation"
    SIMPLE_ACTION = "simple_action"


# ---------------------------------------------------------------------------
# Keyword bank with weights
# ---------------------------------------------------------------------------
_KEYWORDS: dict[TaskCategory, dict[str, float]] = {
    TaskCategory.CODE: {
        "python": 3.0,
        "program": 2.5,
        "code": 3.0,
        "script": 2.5,
        "automate": 2.0,
        "function": 2.0,
        "algorithm": 2.5,
        "debug": 2.5,
        "coding": 3.0,
        "developer": 1.5,
        "compile": 2.0,
        "import": 1.5,
        "class": 1.5,
        "variable": 1.5,
        "loop": 1.5,
        "regex": 2.0,
        "api": 1.5,
        "json": 1.5,
        "html": 1.5,
        "css": 1.5,
        "javascript": 2.0,
        "java": 2.0,
        "rust": 2.0,
        "write a program": 3.5,
        "write code": 3.5,
        "fix the bug": 3.0,
        "refactor": 2.5,
    },
    TaskCategory.VISION: {
        "see": 2.0,
        "look": 2.0,
        "capture": 2.5,
        "screenshot": 3.0,
        "screen": 2.5,
        "what's on screen": 3.5,
        "what is on my screen": 3.5,
        "read text": 2.5,
        "find on screen": 3.0,
        "ocr": 3.0,
        "visual": 2.0,
        "image": 1.5,
        "display": 1.5,
        "monitor": 1.5,
        "window": 1.5,
    },
    TaskCategory.ANALYSIS: {
        "analyze": 3.0,
        "analyse": 3.0,
        "understand": 2.0,
        "interpret": 2.5,
        "insights": 2.5,
        "pattern": 2.0,
        "trend": 2.0,
        "meaning": 1.5,
        "data": 1.5,
        "compare": 2.0,
        "evaluate": 2.0,
        "assess": 2.0,
        "review": 1.5,
        "statistics": 2.0,
        "metrics": 2.0,
        "breakdown": 2.0,
    },
    TaskCategory.EXPLANATION: {
        "explain": 3.0,
        "simplify": 2.5,
        "tell me about": 3.0,
        "how does": 2.5,
        "what is": 2.0,
        "what are": 2.0,
        "describe": 2.0,
        "definition": 2.0,
        "meaning of": 2.0,
        "teach me": 2.5,
        "help me understand": 3.0,
        "why does": 2.0,
        "eli5": 3.0,
        "in simple terms": 2.5,
        "summarize": 2.0,
        "summary": 2.0,
    },
    TaskCategory.SIMPLE_ACTION: {
        "open": 1.5,
        "launch": 1.5,
        "start": 1.0,
        "search": 1.5,
        "google": 1.5,
        "youtube": 1.5,
        "type": 1.5,
        "write": 1.0,
        "close": 1.0,
        "click": 1.0,
        "press": 1.0,
        "navigate": 1.0,
        "go to": 1.0,
        "run": 1.0,
        "create file": 1.5,
        "new file": 1.5,
        "open chrome": 2.5,
        "open notepad": 2.5,
        "open calculator": 2.5,
        "search for": 2.0,
        "search google": 2.5,
        "search youtube": 2.5,
    },
}

# Priority order for tie-breaking (lower index == higher priority)
_PRIORITY = [
    TaskCategory.CODE,
    TaskCategory.VISION,
    TaskCategory.ANALYSIS,
    TaskCategory.EXPLANATION,
    TaskCategory.SIMPLE_ACTION,
]


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
@dataclass
class RouteResult:
    category: TaskCategory
    scores: dict[str, float] = field(default_factory=dict)
    matched_keywords: list[str] = field(default_factory=list)


class Router:
    """Deterministic, keyword-weighted task router."""

    def route(self, text: str) -> TaskCategory:
        """Return the best ``TaskCategory`` for *text*."""
        result = self.route_detailed(text)
        return result.category

    def route_detailed(self, text: str) -> RouteResult:
        lower = text.lower()
        scores: dict[TaskCategory, float] = {cat: 0.0 for cat in TaskCategory}
        matched: list[str] = []

        for cat, keywords in _KEYWORDS.items():
            for kw, weight in keywords.items():
                if kw in lower:
                    scores[cat] += weight
                    matched.append(f"{kw}({cat.value}:{weight})")

        # Tie-break by priority
        best_cat = TaskCategory.SIMPLE_ACTION  # default
        best_score = -1.0
        for cat in _PRIORITY:
            s = scores[cat]
            if s > best_score:
                best_score = s
                best_cat = cat

        logger.debug(
            "Router: '%s' -> %s (scores=%s)",
            text[:80],
            best_cat.value,
            {c.value: round(s, 2) for c, s in scores.items()},
        )

        return RouteResult(
            category=best_cat,
            scores={c.value: round(s, 2) for c, s in scores.items()},
            matched_keywords=matched,
        )
