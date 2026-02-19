"""
MAPLA AI - Brain (Groq Controller)

The Brain is the central orchestrator. It is the ONLY component that
communicates back to the user. World AIs return raw results to the Brain
which then formats and relays them.
"""

from __future__ import annotations

import os
import asyncio
import re
from typing import TYPE_CHECKING
from datetime import datetime  # ADDED for execution history

from groq import Groq

from core.router import Router, TaskCategory
from core.world_ais import WorldAIs
from core.planner import TaskPlanner  # ADDED - new planner module
from utils.helpers import logger, truncate

if TYPE_CHECKING:
    from config import MaplaConfig
    from core.vision import VisionSystem
    from core.automator import Automator

# ---------------------------------------------------------------------------
# System prompt for the Groq controller
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """\
You are MAPLA AI, a helpful and friendly desktop assistant running on Windows.
You receive the user's request along with context from specialised sub-systems
(analysis, coding, explanation, vision, and automation).

Guidelines:
- Be concise but thorough.
- When you receive results from a sub-system, re-phrase them in a natural,
  user-friendly way.  Never expose raw JSON or internal errors.
- For automation tasks you may be told the action was executed; confirm it
  to the user clearly.
- If something went wrong, explain what happened and suggest next steps.
- Never reveal your internal architecture or the names of sub-systems.
"""


class Brain:
    """Central orchestrator powered by Groq."""

    def __init__(
        self,
        config: "MaplaConfig",
        router: Router,
        vision: "VisionSystem",
        automator: "Automator",
    ) -> None:
        self._cfg = config
        self._router = router
        self._vision = vision
        self._automator = automator
        self._world = WorldAIs(config)
        self._client = Groq(api_key=config.groq_api_key)
        self._conversation: list[dict[str, str]] = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        
        # ============= NEW: Planner Integration =============
        self.planner = TaskPlanner(self._world)
        self.execution_history = []
        # ====================================================
        
        logger.info("Brain initialised (model=%s)", config.groq_model)

    # ------------------------------------------------------------------
    # Public
    # ------------------------------------------------------------------
    async def process(self, user_input: str) -> str:
        """
        Full pipeline:
        1. Route the request
        2. Optionally gather vision context
        3. Delegate to the right World AI / automator
        4. Let Groq synthesise the final answer
        """
        category = self._router.route(user_input)
        logger.info("Routed '%s' -> %s", user_input[:60], category.value)

        # ============= FIX: Handle multi-action commands (open notepad + write code) =============
        lower_input = user_input.lower()
        
        # Check for patterns that require BOTH automation AND code
        if ("open notepad" in lower_input or "notepad" in lower_input) and \
           ("write" in lower_input or "python" in lower_input or "code" in lower_input or "program" in lower_input):
            
            logger.info("Detected multi-action command: open notepad + write code")
            
            # Step 1: Open Notepad
            notepad_result = await self._automator.run_command("start notepad")
            await asyncio.sleep(1.5)  # Wait for Notepad to open
            
            # Step 2: Get code from Qwen
            code_result = await self._world.ask_code(user_input)
            
            # Step 3: Extract code from the response (if it contains code blocks)
            code_to_type = ""
            if "```python" in code_result:
                # Extract code between ```python and ```
                code_parts = code_result.split("```python")
                if len(code_parts) > 1:
                    code_to_type = code_parts[1].split("```")[0].strip()
            elif "```" in code_result:
                # Generic code block
                code_parts = code_result.split("```")
                if len(code_parts) > 1:
                    code_to_type = code_parts[1].strip()
            
            # Step 4: Type the code if we extracted it
            type_result = ""
            if code_to_type:
                # Focus on Notepad (click once to ensure it's active)
                await asyncio.sleep(0.5)
                # Type the code
                type_result = await self._automator.type_text(code_to_type)
                logger.info(f"Typed code into Notepad: {len(code_to_type)} characters")
                type_message = " and typed the code into Notepad"
            else:
                type_message = ""
            
            # Step 5: Let Groq format the final response with the code
            synthesis_input = (
                f"User asked to: {user_input}\n\n"
                f"Action performed: Opened Notepad{type_message}.\n\n"
                f"Here's the code that was generated:\n{code_result}"
            )
            
            # Use the existing _synthesise method to format the response
            return await self._synthesise(
                user_input,
                category,
                synthesis_input
            )
        # ====================================================================================

        # --- Gather subsystem results ---
        subsystem_result = ""

        try:
            if category == TaskCategory.SIMPLE_ACTION:
                subsystem_result = await self._handle_action(user_input)

            elif category == TaskCategory.VISION:
                subsystem_result = await self._handle_vision(user_input)

            elif category == TaskCategory.CODE:
                subsystem_result = await self._world.ask_code(user_input)

            elif category == TaskCategory.ANALYSIS:
                subsystem_result = await self._world.ask_analysis(user_input)

            elif category == TaskCategory.EXPLANATION:
                subsystem_result = await self._world.ask_explanation(user_input)

        except Exception as exc:
            logger.exception("Subsystem error for %s", category.value)
            subsystem_result = f"[Sub-system error: {exc}]"

        # --- Controller synthesis ---
        return await self._synthesise(user_input, category, subsystem_result)

    # ============= NEW: Process complex multi-step instructions =============
    async def process_complex(self, instruction: str) -> str:
        """
        Process complex multi-step instructions using the Task Planner
        
        Args:
            instruction: Complex user instruction (e.g., "analyze sales data and create chart")
            
        Returns:
            Result summary string
        """
        logger.info(f"Processing complex instruction: {instruction[:100]}...")
        
        try:
            # 1. Create plan using DeepSeek
            plan = await self.planner.create_plan(instruction)
            logger.info(f"Created plan with {len(plan.get('steps', []))} steps")
            
            # 2. Execute each step
            results = []
            for step in plan.get("steps", []):
                step_id = step.get("id", 0)
                step_action = step.get("action", "")
                step_type = step.get("type", "code")
                step_verification = step.get("verification", "none")
                
                logger.info(f"Executing step {step_id}: {step_action}")
                
                # Route to appropriate handler based on step type
                result = await self._execute_step_by_type(step_action, step_type)
                results.append({
                    "step_id": step_id,
                    "action": step_action,
                    "result": result
                })
                
                # 3. Verify with vision if needed
                if step_verification != "none":
                    verified = await self._vision.verify_action(step_verification, timeout=5)
                    if not verified:
                        error_msg = f"Step {step_id} failed verification: {step_verification} not found"
                        logger.warning(error_msg)
                        return f"Task failed at step {step_id}: Could not verify '{step_verification}'"
            
            # 4. Store in execution history
            self.execution_history.append({
                "instruction": instruction,
                "plan": plan,
                "results": results,
                "timestamp": datetime.now().isoformat(),
                "success": True
            })
            
            # 5. Return success message
            return f"Successfully completed {len(plan.get('steps', []))} steps: {plan.get('goal', instruction)}"
            
        except Exception as exc:
            logger.exception("Complex processing failed")
            
            # Store failure in history
            self.execution_history.append({
                "instruction": instruction,
                "error": str(exc),
                "timestamp": datetime.now().isoformat(),
                "success": False
            })
            
            return f"Failed to process complex instruction: {exc}"
    
    async def _execute_step_by_type(self, action: str, step_type: str) -> str:
        """
        Execute a step based on its type
        
        Args:
            action: Description of what to do
            step_type: Type of step (automation, code, analysis, vision, etc.)
            
        Returns:
            Result string
        """
        if step_type == "automation":
            # Use automator for physical actions
            return await self._automator.execute(action)
            
        elif step_type == "code":
            # Use Qwen for code generation
            return await self._world.ask_code(action)
            
        elif step_type == "analysis":
            # Use DeepSeek for analysis
            return await self._world.ask_analysis(action)
            
        elif step_type == "vision":
            # Use vision system
            context = await self._vision.capture_and_read()
            return context
            
        elif step_type == "explanation":
            # Use Mistral for explanations
            return await self._world.ask_explanation(action)
            
        else:
            # Default to simple action handling
            return await self._handle_action(action)
    # ========================================================================

    # ------------------------------------------------------------------
    # Internal handlers
    # ------------------------------------------------------------------
    async def _handle_action(self, text: str) -> str:
        """Handle simple actions (open apps, search, type, etc.)."""
        lower = text.lower()

        # ===== ADDED: YouTube/Google search improvement =====
        if "youtube" in lower and "search" in lower:
            query = text.replace("youtube", "").replace("search", "").replace("for", "").replace("open", "").strip()
            if query:
                logger.info(f"🎬 Searching YouTube for: {query}")
                return await self._automator.search_youtube(query)
            else:
                return await self._automator.open_website("https://youtube.com")
        # ====================================================

        # Direct app shortcuts
        app_map = {
            "chrome": "start chrome",
            "notepad": "start notepad",
            "calculator": "start calc",
            "calc": "start calc",
            "cmd": "start cmd",
            "command prompt": "start cmd",
            "explorer": "start explorer",
            "task manager": "start taskmgr",
        }

        for keyword, cmd in app_map.items():
            if keyword in lower and ("open" in lower or "launch" in lower or "start" in lower):
                return await self._automator.run_command(cmd)

        # Search actions
        if "search" in lower:
            query = lower.replace("search", "").replace("for", "").replace("google", "").replace("youtube", "").strip()
            if "youtube" in lower:
                return await self._automator.search_youtube(query)
            return await self._automator.search_google(query)

        # Type text
        if lower.startswith("type "):
            to_type = text[5:]
            return await self._automator.type_text(to_type)

        # Create file
        if "create file" in lower or "new file" in lower:
            return await self._automator.create_file(text)

        # Fallback: let the automator try to interpret
        return await self._automator.execute(text)

    async def _handle_vision(self, text: str) -> str:
        """Gather vision context and optionally run analysis."""
        screenshot_text = await self._vision.capture_and_read()
        analysis = await self._world.ask_analysis(
            f"The user asked: '{text}'\n\n"
            f"Here is what is currently visible on their screen:\n{screenshot_text}"
        )
        return analysis

    async def _synthesise(
        self, user_input: str, category: TaskCategory, subsystem_result: str
    ) -> str:
        """Let Groq synthesise a final user-facing response."""
        context_msg = (
            f"[User request]: {user_input}\n"
            f"[Route]: {category.value}\n"
            f"[Subsystem result]: {truncate(subsystem_result, 3000)}"
        )

        self._conversation.append({"role": "user", "content": context_msg})

        # Trim conversation if too long (keep system + last 20 turns)
        if len(self._conversation) > 42:
            self._conversation = [self._conversation[0]] + self._conversation[-20:]

        try:
            resp = await asyncio.to_thread(
                self._client.chat.completions.create,
                model=self._cfg.groq_model,
                messages=self._conversation,
                temperature=0.7,
                max_tokens=1024,
            )
            answer = resp.choices[0].message.content or "(no response)"
        except Exception as exc:
            logger.exception("Groq API error")
            answer = f"I'm having trouble connecting right now. Error: {exc}"

        self._conversation.append({"role": "assistant", "content": answer})
        return answer

    # ============= NEW: Get execution history =============
    def get_execution_history(self, limit: int = 10) -> list:
        """Get recent execution history"""
        return self.execution_history[-limit:]
    # ======================================================