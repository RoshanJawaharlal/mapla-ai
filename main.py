#!/usr/bin/env python3
"""
MAPLA AI - Entry Point

No business logic lives here. This module wires together the core
components and runs the interactive loop.
"""

import asyncio
import sys

from colorama import init as colorama_init

from config import load_config
from core.brain import Brain
from core.router import Router, TaskCategory
from core.vision import VisionSystem
from core.automator import Automator
from utils.helpers import (
    CommandHistory,
    logger,
    print_header,
    print_response,
    print_error,
    print_info,
)
from utils.audio import listen, speak

# ---------------------------------------------------------------------------
# System commands (handled before the AI pipeline)
# ---------------------------------------------------------------------------
SYSTEM_COMMANDS = {
    "exit", "quit", "bye",
    "help",
    "status",
    "history",
    "vision test",
    "demo",
    "voice",
    "clear",
}


def _print_help() -> None:
    print_info(
        "Available commands:\n"
        "  help         - Show this message\n"
        "  status       - Show system status\n"
        "  history      - Show recent command history\n"
        "  vision test  - Run a quick vision test\n"
        "  voice        - Use voice input for the next command\n"
        "  demo         - Run demo mode\n"
        "  clear        - Clear the terminal\n"
        "  exit / quit  - Shut down MAPLA AI"
    )


async def _run_demo(brain: "Brain", automator: "Automator") -> None:
    """Execute a handful of showcase commands."""
    demos = [
        "what time is it?",
        "open notepad",
        "explain what an API is in simple terms",
    ]
    for cmd in demos:
        print_info(f"[DEMO] > {cmd}")
        result = await brain.process(cmd)
        print_response(result)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
async def main() -> None:
    colorama_init()
    print_header()

    # 1. Load config (exits on validation errors)
    cfg = load_config()
    cfg.print_status()

    # 2. Build components
    vision = VisionSystem(cfg)
    automator = Automator(cfg, vision)
    router = Router()
    brain = Brain(cfg, router, vision, automator)
    history = CommandHistory(limit=cfg.command_history_limit)
    history.load()

    print_info("MAPLA AI is ready. How can I help you?\n")

    # 3. Interactive loop
    try:
        while True:
            try:
                user_input = input("You: ").strip()
            except EOFError:
                break

            if not user_input:
                continue

            lower = user_input.lower()

            # --- system commands ---
            if lower in ("exit", "quit", "bye"):
                print_response("Goodbye! See you next time.")
                speak("Goodbye!")
                break

            if lower == "help":
                _print_help()
                continue

            if lower == "status":
                cfg.print_status()
                vision.print_status()
                continue

            if lower == "history":
                items = history.recent(10)
                if not items:
                    print_info("No history yet.")
                else:
                    for h in items:
                        print(f"  [{h['timestamp']}] {h['command']}  ->  {h['route']}")
                continue

            if lower == "vision test":
                result = await vision.test()
                print_response(result)
                continue

            if lower == "voice":
                print_info("Switching to voice input...")
                spoken = listen()
                if spoken:
                    print_info(f"You said: {spoken}")
                    user_input = spoken
                else:
                    print_error("Could not capture speech. Try again or type your command.")
                    continue

            if lower == "demo":
                await _run_demo(brain, automator)
                continue

            if lower == "clear":
                import os
                os.system("cls" if sys.platform == "win32" else "clear")
                continue

            # --- AI pipeline ---
            try:
                route = router.route(user_input)
                result = await brain.process(user_input)
                print_response(result)
                history.add(user_input, route.value, result)
            except Exception as exc:
                logger.exception("Pipeline error")
                print_error(f"Something went wrong: {exc}")

    except KeyboardInterrupt:
        print_response("\nInterrupted. Goodbye!")

    # 4. Shutdown
    history.save()
    logger.info("MAPLA AI shut down cleanly.")


if __name__ == "__main__":
    asyncio.run(main())
