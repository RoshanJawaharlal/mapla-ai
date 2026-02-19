"""
Simple test without API calls
"""

print("🧪 Testing MAPLA AI Structure")
print("="*50)

# Test 1: Check if files exist
import os
from pathlib import Path

files_to_check = [
    "core/planner.py",
    "core/brain.py",
    "core/world_ais.py",
    "utils/file_utils.py",
    "controllers/browser.py",
    "controllers/excel.py",
    "controllers/terminal.py"
]

print("\n📁 Checking files:")
for file in files_to_check:
    if Path(file).exists():
        print(f"✅ {file} exists")
    else:
        print(f"❌ {file} missing")

# Test 2: Check imports
print("\n📦 Checking imports:")
try:
    from core.planner import TaskPlanner
    print("✅ TaskPlanner import successful")
except Exception as e:
    print(f"❌ TaskPlanner import failed: {e}")

try:
    from utils.file_utils import FileIntelligence
    print("✅ FileIntelligence import successful")
except Exception as e:
    print(f"❌ FileIntelligence import failed: {e}")

print("\n" + "="*50)
print("✅ Structure test complete")