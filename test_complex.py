"""
Test complex multi-step commands
"""

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from config import MaplaConfig
from core.vision import VisionSystem
from core.automator import Automator
from core.router import Router
from core.world_ais import WorldAIs
from core.brain import Brain

async def test_complex():
    print("🧪 Testing Complex Commands")
    print("="*50)
    
    # Initialize
    cfg = MaplaConfig()
    vision = VisionSystem(cfg)
    automator = Automator(cfg, vision)
    router = Router()
    world_ais = WorldAIs(cfg)
    brain = Brain(cfg, router, vision, automator)
    
    # Test complex command
    cmd = "open notepad and write a Python program for factorial"
    print(f"\n📝 Command: {cmd}")
    
    result = await brain.process_complex(cmd)
    print(f"\n✅ Result: {result}")
    
    # Check execution history
    history = brain.get_execution_history()
    print(f"\n📊 History: {len(history)} tasks recorded")

if __name__ == "__main__":
    asyncio.run(test_complex())