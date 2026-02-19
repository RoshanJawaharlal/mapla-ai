#!/usr/bin/env python
"""
MAPLA AI - Safe Runner
"""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

try:
    from main import main
    import asyncio
    asyncio.run(main())
except KeyboardInterrupt:
    print("\n\n👋 Goodbye!")
except Exception as e:
    print(f"\n❌ Error: {e}")
    print("\n💡 Tips:")
    print("1. Check your .env file has correct API keys")
    print("2. Run: python simple_test.py")
    print("3. Check internet connection")