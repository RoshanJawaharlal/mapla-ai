"""
MAPLA AI - Task Planner for our project
Decomposes complex instructions into steps
"""

import json
from typing import Dict, Any

class TaskPlanner:
    """Breaks down complex tasks into step-by-step plans"""

    def __init__(self, world_ais):
        self.world_ais = world_ais
        self.current_plan = None
        self.step_results = {}

    async def create_plan(self, instruction: str) -> Dict[str, Any]:
        """Convert user instruction to executable plan"""
        
        # Store instruction for error handling
        self.current_instruction = instruction

        prompt = f"""
        Create a step-by-step plan for this instruction: "{instruction}"

        Consider what apps/files/actions are needed.

        Return JSON format only:
        {{
            "goal": "Overall objective",
            "steps": [
                {{
                    "id": 1,
                    "action": "open notepad",
                    "type": "automation",
                    "verification": "notepad window"
                }}
            ]
        }}
        """

        try:
            response = await self.world_ais.ask_analysis(prompt)
            return self._parse_plan(response, instruction)
        except Exception as e:
            print(f"⚠️ Planner error: {e}")
            # Return simple plan on error
            return {
                "goal": instruction,
                "steps": [{
                    "id": 1,
                    "action": instruction,
                    "type": "code",
                    "verification": "none"
                }]
            }

    def _parse_plan(self, response: str, instruction: str) -> Dict:
        """Parse AI response into structured plan"""
        try:
            if "```json" in response:
                json_str = response.split("```json")[1].split("```")[0]
            elif "```" in response:
                json_str = response.split("```")[1].split("```")[0]
            else:
                json_str = response
            return json.loads(json_str)
        except:
            # Simple fallback with instruction
            return {
                "goal": instruction,
                "steps": [{
                    "id": 1,
                    "action": instruction,
                    "type": "code",
                    "verification": "none"
                }]
            }