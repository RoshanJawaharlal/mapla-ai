"""
MAPLA AI - Main Orchestrator
Coordinates all components
"""

from core.planner import TaskPlanner
from controllers.browser import BrowserController
from controllers.excel import ExcelController
from controllers.terminal import TerminalController
from utils.file_utils import FileIntelligence

class Orchestrator:
    def __init__(self, brain, vision, automator, world_ais):
        self.brain = brain
        self.vision = vision
        self.automator = automator
        self.world_ais = world_ais
        
        # Initialize components
        self.planner = TaskPlanner(world_ais)
        self.browser = BrowserController(automator)
        self.excel = ExcelController(automator)
        self.terminal = TerminalController()
        self.files = FileIntelligence()
        
        # State
        self.memory = []
        self.context = {}
    
    async def process(self, instruction: str) -> str:
        """Process instruction using all components"""
        
        # 1. Get visual context
        screen = await self.vision.analyze_screen_context()
        
        # 2. Create plan
        plan = await self.planner.create_plan(instruction)
        
        # 3. Execute steps
        for step in plan["steps"]:
            result = await self._route_step(step)
            self.memory.append(result)
        
        # 4. Return result
        return f"Completed: {plan['goal']}"
    
    async def _route_step(self, step: dict) -> dict:
        """Route step to correct controller"""
        action = step["action"].lower()
        
        if "browser" in action or "search" in action or "youtube" in action:
            return await self.browser.search_google(action)
        elif "excel" in action or "sheet" in action:
            return await self.excel.analyze("data.xlsx")
        elif "terminal" in action or "cmd" in action or "command" in action:
            return await self.terminal.run(action)
        elif "file" in action:
            return await self.files.read_file(action)
        else:
            # Use existing brain
            return await self.brain.process(action)