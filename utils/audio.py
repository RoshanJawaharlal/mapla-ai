"""
MAPLA AI - Voice input / output helpers (optional).
Enhanced with Jarvis-style features, wake word detection, and multiple TTS engines.
"""

import asyncio
import queue
import tempfile
from pathlib import Path
from typing import Optional, Callable

from utils.helpers import logger, print_info, print_error

# ---------------------------------------------------------------------------
# Text-to-Speech - Enhanced with multiple engines
# ---------------------------------------------------------------------------
_tts_engine = None
_tts_engine_type = None


def _get_tts():
    """Initialize TTS engine with multiple fallbacks"""
    global _tts_engine, _tts_engine_type
    
    if _tts_engine is not None:
        return _tts_engine if _tts_engine else None
    
    # Try pyttsx3 first (offline)
    try:
        import pyttsx3
        _tts_engine = pyttsx3.init()
        _tts_engine.setProperty("rate", 180)
        _tts_engine.setProperty("volume", 0.9)
        
        # Try to find a good voice
        voices = _tts_engine.getProperty("voices")
        for v in voices:
            if "david" in v.name.lower() or "zira" in v.name.lower():
                _tts_engine.setProperty("voice", v.id)
                break
        _tts_engine_type = "pyttsx3"
        logger.info("✅ TTS: pyttsx3 initialized")
        return _tts_engine
    except Exception as exc:
        logger.warning("pyttsx3 unavailable: %s", exc)
    
    # Try edge-tts (better quality, online)
    try:
        import edge_tts
        _tts_engine = "edge"
        _tts_engine_type = "edge"
        logger.info("✅ TTS: edge-tts available")
        return _tts_engine
    except:
        pass
    
    # Try gTTS (online, simple)
    try:
        from gtts import gTTS
        _tts_engine = "gtts"
        _tts_engine_type = "gtts"
        logger.info("✅ TTS: gTTS available")
        return _tts_engine
    except:
        pass
    
    _tts_engine = False  # sentinel
    logger.warning("⚠️ No TTS engine available - voice output disabled")
    return None


# ✅ FIXED: Made speak async
async def speak(text: str) -> None:
    """Speak *text* aloud with enhanced Jarvis-style voice."""
    engine = _get_tts()
    if engine is None:
        return
    
    try:
        if _tts_engine_type == "pyttsx3":
            # Run pyttsx3 in thread to not block
            await asyncio.to_thread(engine.say, text)
            await asyncio.to_thread(engine.runAndWait)
        elif _tts_engine_type == "edge":
            # Run edge-tts asynchronously
            await _speak_edge(text)
        elif _tts_engine_type == "gtts":
            # Run gTTS in thread
            await asyncio.to_thread(_speak_gtts, text)
    except Exception as exc:
        logger.warning("TTS error: %s", exc)


def _speak_gtts(text: str):
    """Use gTTS for speech"""
    try:
        from gtts import gTTS
        import pygame
        import os
        import tempfile
        
        tts_file = Path(tempfile.gettempdir()) / f"mapla_voice_{hash(text)}.mp3"
        tts = gTTS(text=text, lang='en', slow=False)
        tts.save(str(tts_file))
        
        pygame.mixer.init()
        pygame.mixer.music.load(str(tts_file))
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            import time
            time.sleep(0.1)
        
        # Cleanup
        try:
            tts_file.unlink()
        except:
            pass
    except Exception as e:
        logger.error(f"gTTS error: {e}")


async def _speak_edge(text: str):
    """Use edge-tts for high-quality speech"""
    try:
        import edge_tts
        import pygame
        
        voice = "en-US-JennyNeural"  # Jarvis-style female voice
        tts_file = Path(tempfile.gettempdir()) / f"mapla_voice_{hash(text)}.mp3"
        
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(str(tts_file))
        
        pygame.mixer.init()
        pygame.mixer.music.load(str(tts_file))
        pygame.mixer.music.play()
        while pygame.mixer.music.get_busy():
            await asyncio.sleep(0.1)
        
        # Cleanup
        try:
            tts_file.unlink()
        except:
            pass
    except Exception as e:
        logger.error(f"edge-tts error: {e}")


# ---------------------------------------------------------------------------
# Speech-to-Text (microphone) - Enhanced with wake word
# ---------------------------------------------------------------------------
def listen(timeout: int = 5, phrase_limit: int = 15) -> str | None:
    """
    Listen for speech via the default microphone and return the transcribed
    text.  Returns ``None`` on failure or if the library is missing.
    """
    try:
        import speech_recognition as sr
    except ImportError:
        print_error("SpeechRecognition library not installed. Using text input.")
        return None

    recognizer = sr.Recognizer()
    recognizer.dynamic_energy_threshold = True
    recognizer.energy_threshold = 3000  # Adjust for sensitivity

    try:
        with sr.Microphone() as source:
            print_info("🎤 Listening... (speak now)")
            recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = recognizer.listen(source, timeout=timeout, phrase_time_limit=phrase_limit)

        print_info("🔄 Processing speech...")
        text = recognizer.recognize_google(audio, language="en-US", show_all=False)
        
        if text:
            print_info(f"🗣️ You said: {text}")
            return text.strip()
        return None

    except sr.WaitTimeoutError:
        logger.debug("Listening timeout")
        return None
    except sr.UnknownValueError:
        logger.debug("Could not understand audio")
        return None
    except Exception as exc:
        logger.warning("Speech recognition error: %s", exc)
        return None


# ---------------------------------------------------------------------------
# Wake word detection
# ---------------------------------------------------------------------------
def detect_wake_word(text: str, wake_words: list = None) -> bool:
    """Detect if wake word is present in the text"""
    if wake_words is None:
        wake_words = ["hey jarvis", "jarvis", "ok jarvis", "hello jarvis"]
    
    text_lower = text.lower()
    for word in wake_words:
        if word in text_lower:
            return True
    return False


# ---------------------------------------------------------------------------
# Continuous listening with wake word
# ---------------------------------------------------------------------------
class VoiceAssistant:
    """Continuous voice assistant with wake word detection"""
    
    def __init__(self, wake_words=None):
        self.wake_words = wake_words or ["hey jarvis", "jarvis"]
        self.is_listening = False
        self.callback = None
        self._running = False
    
    def start(self, callback: Callable):
        """Start continuous listening"""
        self.callback = callback
        self._running = True
        print_info("🎙️ Voice assistant active - Say 'Hey Jarvis' to activate")
        
        while self._running:
            text = listen(timeout=1)
            if text and detect_wake_word(text, self.wake_words):
                print_info("👋 Wake word detected!")
                # ✅ FIX: Use asyncio.run for async speak
                asyncio.run(speak("Yes sir?"))
                
                # Listen for command
                command = listen(timeout=5)
                if command:
                    callback(command)
    
    def stop(self):
        """Stop listening"""
        self._running = False
        print_info("🛑 Voice assistant stopped")


# ---------------------------------------------------------------------------
# Async version for integration with main loop
# ---------------------------------------------------------------------------
class AsyncVoiceAssistant:
    """Async voice assistant for integration with asyncio"""
    
    def __init__(self, wake_words=None):
        self.wake_words = wake_words or ["hey jarvis", "jarvis"]
        self.callback = None
        self._running = False
        self._queue = queue.Queue()
    
    async def start(self, callback: Callable):
        """Start async voice assistant"""
        self.callback = callback
        self._running = True
        print_info("🎙️ Async voice assistant active - Say 'Hey Jarvis'")
        
        while self._running:
            text = await asyncio.to_thread(listen, timeout=1)
            if text and detect_wake_word(text, self.wake_words):
                print_info("👋 Wake word detected!")
                await speak("Yes sir?")  # ✅ Now this works because speak is async
                
                command = await asyncio.to_thread(listen, timeout=5)
                if command:
                    await callback(command)
            await asyncio.sleep(0.1)
    
    def stop(self):
        """Stop listening"""
        self._running = False


# ---------------------------------------------------------------------------
# Easy-to-use functions
# ---------------------------------------------------------------------------
def say(text: str) -> None:
    """Alias for speak() - Note: This is sync, use asyncio.create_task for async"""
    asyncio.create_task(speak(text))


async def get_voice_command() -> str | None:
    """Get a single voice command (async version)"""
    return await asyncio.to_thread(listen)


# ---------------------------------------------------------------------------
# Test function
# ---------------------------------------------------------------------------
async def test_voice():
    """Test voice input and output"""
    print_info("Testing voice system...")
    
    # Test TTS
    await speak("Hello, I am Jarvis. Testing voice output.")
    
    # Test STT
    print_info("Please say something...")
    text = await asyncio.to_thread(listen, timeout=5)
    if text:
        print_info(f"You said: {text}")
        await speak(f"You said: {text}")
    else:
        print_error("No speech detected")


if __name__ == "__main__":
    asyncio.run(test_voice())