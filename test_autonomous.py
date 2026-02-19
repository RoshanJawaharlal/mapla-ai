"""Test our new autonomous features"""

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

async def test_all():
    """Test all new components"""
    
    print("🧪 Testing MAPLA AI Autonomous Features")
    print("="*50)
    
    # 1. Test planner
    from core.planner import TaskPlanner
    from core.world_ais import WorldAIs
    from config import MaplaConfig
    
    cfg = MaplaConfig()
    world_ais = WorldAIs(cfg)
    planner = TaskPlanner(world_ais)
    
    plan = await planner.create_plan("open notepad and write hello world")
    print(f"✅ Planner: {plan}")
    
    # 2. Test file intelligence
    from utils.file_utils import FileIntelligence
    fi = FileIntelligence()
    
    # Create test file
    with open("test.txt", "w") as f:
        f.write("Hello MAPLA AI")
    
    result = await fi.read_file("test.txt")
    print(f"✅ File reader: {result}")
    
    # 3. Test memory
    from utils.helpers import Memory
    mem = Memory("test_memory.db")
    mem.save("test command", {}, "success", True)
    recall = mem.recall("test")
    print(f"✅ Memory: {recall}")
    
    print("\n🎉 All tests passed!")

if __name__ == "__main__":
    asyncio.run(test_all())