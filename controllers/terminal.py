"""
MAPLA AI - Terminal Controller
"""

import subprocess
import asyncio

class TerminalController:
    def __init__(self):
        self.last_output = ""
    
    async def run(self, command: str):
        process = await asyncio.create_subprocess_shell(
            command,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        stdout, stderr = await process.communicate()
        
        return {
            "command": command,
            "stdout": stdout.decode()[:1000],
            "stderr": stderr.decode()[:500],
            "success": process.returncode == 0
        }