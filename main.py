#!/usr/bin/env python3
"""
MAPLA AI - Entry Point

No business logic lives here. This module wires together the core
components and runs the interactive loop.
"""

import asyncio
import sys
import os
import argparse

from colorama import init as colorama_init

from config import load_config
from core.brain import Brain
from core.router import Router, TaskCategory
from core.vision import VisionSystem
from core.automator import Automator
from core.world_ais import WorldAIs
from core.orchestrator import Orchestrator
from utils.helpers import (
    CommandHistory,
    Memory,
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
    "voice-mode",
    "autonomous",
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
        "  voice-mode   - Enter always-on voice mode (continuous listening)\n"
        "  autonomous   - Enter autonomous mode for complex tasks\n"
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
# Always-on Voice Mode
# ---------------------------------------------------------------------------
async def _voice_mode(brain: "Brain") -> None:
    """Continuous voice input mode with wake word detection"""
    
    print("""
    ╔══════════════════════════════════════════════╗
    ║   🎤 MAPLA AI - ALWAYS-ON VOICE MODE        ║
    ║   Say "Hey Mapla" to activate               ║
    ║   Say "exit voice" to quit                  ║
    ╚══════════════════════════════════════════════╝
    """)
    
    await speak("Voice mode activated. Say Hey Mapla to start.")
    wake_word = "hey mapla"
    running = True
    
    while running:
        try:
            # Always listen
            print("\n🎤 Listening... (say 'hey mapla' to activate)")
            text = await asyncio.to_thread(listen, timeout=1)
            
            if not text:
                continue
            
            print(f"📝 Heard: {text}")
            text_lower = text.lower()
            
            # Check for exit
            if "exit voice" in text_lower or "quit voice" in text_lower:
                await speak("Exiting voice mode")
                running = False
                break
            
            # Check for wake word
            if wake_word in text_lower:
                await speak("Yes sir?")
                print("👂 Listening for command...")
                
                # Listen for actual command
                command = await asyncio.to_thread(listen, timeout=5)
                
                if command:
                    print(f"🎯 Command: {command}")
                    
                    # Process command with MAPLA
                    result = await brain.process(command)
                    
                    # Speak response
                    if isinstance(result, str):
                        response = result
                    else:
                        response = "Task completed"
                    
                    await speak(response)
                else:
                    await speak("I didn't catch that")
            
            # Direct commands without wake word (for simple commands)
            elif len(text) > 3 and text_lower not in ["exit", "quit", "bye"]:
                print(f"⚡ Direct command: {text}")
                result = await brain.process(text)
                
                if isinstance(result, str):
                    response = result
                else:
                    response = "Task completed"
                
                await speak(response)
                
        except Exception as e:
            print(f"❌ Voice mode error: {e}")
            await asyncio.sleep(1)
    
    print_info("Exited voice mode")


# ---------------------------------------------------------------------------
# Autonomous Mode
# ---------------------------------------------------------------------------
async def _autonomous_mode(cfg, vision, automator, world_ais, router, brain) -> None:
    """Autonomous mode for complex multi-step tasks"""
    
    # Initialize orchestrator
    orchestrator = Orchestrator(brain, vision, automator, world_ais)
    memory = Memory()
    
    print("""
    ╔══════════════════════════════════════════════╗
    ║   🚀 MAPLA AI - AUTONOMOUS MODE             ║
    ║   I can handle complex multi-step tasks!    ║
    ║   Type 'exit' to return to normal mode      ║
    ╚══════════════════════════════════════════════╝
    """)
    
    await speak("Autonomous mode activated. I can handle complex tasks.")
    
    while True:
        try:
            cmd = input("\nYou: ").strip()
            
            if cmd.lower() in ['exit', 'quit', 'back']:
                await speak("Exiting autonomous mode")
                break
            elif cmd.lower() == 'voice':
                # Voice input in autonomous mode
                print_info("Listening...")
                cmd = await asyncio.to_thread(listen, timeout=5)
                if not cmd:
                    print_error("No speech detected")
                    continue
                print_info(f"You said: {cmd}")
            
            if not cmd:
                continue
            
            # Process with orchestrator
            result = await orchestrator.process(cmd)
            print(f"\nMAPLA: {result}")
            
            # Save to memory
            memory.save(cmd, {}, result, True)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print_error(f"Error: {e}")


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
async def main() -> None:
    # Parse command line arguments
    parser = argparse.ArgumentParser(description="MAPLA AI - Your Desktop Assistant")
    parser.add_argument('--voice', action='store_true', help='Start in always-on voice mode')
    parser.add_argument('--autonomous', action='store_true', help='Start in autonomous mode')
    parser.add_argument('command', nargs='*', help='Single command to execute')
    args = parser.parse_args()
    
    colorama_init()
    print_header()

    # 1. Load config (exits on validation errors)
    cfg = load_config()
    cfg.print_status()

    # 2. Build components
    vision = VisionSystem(cfg)
    automator = Automator(cfg, vision)
    router = Router()
    world_ais = WorldAIs(cfg)
    brain = Brain(cfg, router, vision, automator)
    history = CommandHistory(limit=cfg.command_history_limit)
    history.load()

    # 3. Handle command line modes
    if args.voice:
        await _voice_mode(brain)
        return
    
    if args.autonomous:
        await _autonomous_mode(cfg, vision, automator, world_ais, router, brain)
        return
    
    if args.command:
        # Single command mode
        cmd = ' '.join(args.command)
        print_info(f"Executing: {cmd}")
        result = await brain.process(cmd)
        print_response(result)
        return

    # 4. Interactive mode
    print_info("MAPLA AI is ready. How can I help you?\n")
    print_info("Type 'help' for commands, 'voice-mode' for continuous voice, 'autonomous' for complex tasks")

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
                await speak("Goodbye!")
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
                print_info("Switching to voice input for one command...")
                spoken = await asyncio.to_thread(listen, timeout=5)
                if spoken:
                    print_info(f"You said: {spoken}")
                    user_input = spoken
                else:
                    print_error("Could not capture speech. Try again or type your command.")
                    continue

            if lower == "voice-mode":
                await _voice_mode(brain)
                continue

            if lower == "autonomous":
                await _autonomous_mode(cfg, vision, automator, world_ais, router, brain)
                continue

            if lower == "demo":
                await _run_demo(brain, automator)
                continue

            if lower == "clear":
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
        await speak("Goodbye!")

    # 5. Shutdown
    history.save()
    logger.info("MAPLA AI shut down cleanly.")


if __name__ == "__main__":
    asyncio.run(main())