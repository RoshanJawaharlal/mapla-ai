"""
MAPLA AI - Excel Controller
"""

import pandas as pd
import os

class ExcelController:
    def __init__(self, automator):
        self.automator = automator
    
    async def analyze(self, filepath: str):
        df = pd.read_excel(filepath)
        
        # Open Excel
        await self.automator.open_app("excel")
        await asyncio.sleep(1)
        
        return {
            "file": filepath,
            "sheets": list(df.keys()) if hasattr(df, 'keys') else ["Sheet1"],
            "summary": df.describe().to_dict() if hasattr(df, 'describe') else {}
        }