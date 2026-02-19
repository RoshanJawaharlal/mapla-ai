"""
MAPLA AI - Always-on Voice Mode
Run this separately for continuous voice input
"""

import asyncio
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from utils.audio import listen, speak
from main import MaplaAI

class AlwaysOnVoice:
    def __init__(self):
        self.mapla = MaplaAI()
        self.running = True
        self.wake_word = "hey mapla"
        
    async def process_voice_commands(self):
        """Continuously listen and process voice commands"""
        print("""
        ╔══════════════════════════════════════════════╗
        ║   🎤 MAPLA AI - ALWAYS-ON VOICE MODE        ║
        ║   Say "Hey Mapla" to activate               ║
        ║   Say "exit voice" to quit                   ║
        ╚══════════════════════════════════════════════╝
        """)
        
        await speak("Voice mode activated. Say Hey Mapla to start.")
        
        while self.running:
            try:
                # Always listen
                print("\n🎤 Listening... (say 'hey mapla' to activate)")
                text = await asyncio.to_thread(listen, timeout=1)
                
                if not text:
                    continue
                
                print(f"📝 Heard: {text}")
                
                # Check for wake word
                if self.wake_word in text.lower():
                    await speak("Yes sir?")
                    print("👂 Listening for command...")
                    
                    # Listen for actual command
                    command = await asyncio.to_thread(listen, timeout=5)
                    
                    if command:
                        print(f"🎯 Command: {command}")
                        
                        # Check for exit
                        if "exit voice" in command.lower():
                            await speak("Exiting voice mode")
                            self.running = False
                            break
                        
                        # Process command with MAPLA
                        result = await self.mapla.process_command(command)
                        
                        # Speak response
                        if isinstance(result, dict):
                            response = result.get('message', 'Task completed')
                        else:
                            response = str(result)
                        
                        await speak(response)
                    else:
                        await speak("I didn't catch that")
                
                # Direct commands without wake word (optional)
                elif len(text) > 3 and not self.wake_word in text.lower():
                    # Process short commands directly
                    if text.lower() in ["exit", "quit", "bye"]:
                        await speak("Goodbye!")
                        self.running = False
                        break
                    
                    print(f"⚡ Direct command: {text}")
                    result = await self.mapla.process_command(text)
                    
                    if isinstance(result, dict):
                        response = result.get('message', 'Task completed')
                    else:
                        response = str(result)
                    
                    await speak(response)
                    
            except Exception as e:
                print(f"❌ Error: {e}")
                await asyncio.sleep(1)
    
    def run(self):
        """Run the voice mode"""
        asyncio.run(self.process_voice_commands())

if __name__ == "__main__":
    voice = AlwaysOnVoice()
    voice.run()