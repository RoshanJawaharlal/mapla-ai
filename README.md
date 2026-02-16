# MAPLA AI

A local agentic AI assistant for Windows that combines multiple specialised AI models with computer vision and desktop automation.

## Architecture

```
User (voice / text)
      |
  Groq Controller  (central brain - only AI that talks to the user)
      |
    Router  (deterministic keyword-weighted task routing)
      |
  World AIs  (one per task, via OpenRouter)
  - DeepSeek   -> analysis / understanding
  - Qwen       -> coding / automation
  - Mistral    -> explanation / friendly responses
      |
  Vision System  (screenshot capture, OCR, verification)
      |
  Automator  (open apps, type, create files, search)
      |
  Result -> Groq -> User
```

## Quick Start

### 1. Prerequisites

- **Python 3.10+** on **Windows 10/11**
- **Tesseract OCR** installed and on your PATH (or use EasyOCR)
  - Download: <https://github.com/UB-Mannheim/tesseract/wiki>

### 2. Install Dependencies

```bash
cd mapla-ai
pip install -r requirements.txt
```

### 3. Configure API Keys

```bash
copy .env.example .env
# Edit .env and add your GROQ_API_KEY and OPENROUTER_API_KEY
```

### 4. Run

```bash
python main.py
```

## Commands

| Command        | Description                           |
| -------------- | ------------------------------------- |
| `help`         | Show available commands               |
| `status`       | Display system configuration          |
| `history`      | Show recent command history           |
| `vision test`  | Run a quick vision self-test          |
| `voice`        | Switch to voice input for one command |
| `demo`         | Run a series of demo commands         |
| `clear`        | Clear the terminal                    |
| `exit` / `quit`| Shut down MAPLA AI                    |

## Project Structure

```
mapla-ai/
  main.py            Entry point (no business logic)
  config.py           Centralised configuration with validation
  requirements.txt    All dependencies
  .env.example        API key template
  core/
    brain.py          Groq controller / orchestrator
    router.py         Deterministic task router
    world_ais.py      DeepSeek, Qwen, Mistral via OpenRouter
    vision.py         Screenshot + OCR + verification
    automator.py      Windows desktop automation
  utils/
    audio.py          Voice input / TTS (optional)
    helpers.py        Logging, printing, history, text utils
  tests/
    test_mapla.py     Comprehensive test suite
  data/               Auto-created at runtime
    screenshots/
    logs/
    temp/
```

## Running Tests

```bash
cd mapla-ai
pytest tests/ -v
```

## Configuration Reference

All settings are read from `.env`. See `.env.example` for the full list.

| Variable              | Default                                   | Description                  |
| --------------------- | ----------------------------------------- | ---------------------------- |
| `GROQ_API_KEY`        | *(required)*                              | Groq API key                 |
| `OPENROUTER_API_KEY`  | *(required)*                              | OpenRouter API key           |
| `GROQ_MODEL`          | `llama-3.3-70b-versatile`                 | Groq controller model        |
| `WORLD_AI_ANALYSIS`   | `deepseek/deepseek-chat`                  | Analysis model               |
| `WORLD_AI_CODE`       | `qwen/qwen-2.5-coder-32b-instruct`       | Coding model                 |
| `WORLD_AI_EXPLANATION` | `mistralai/mistral-large-2411`           | Explanation model            |
| `ENABLE_VISION`       | `true`                                    | Enable the vision subsystem  |
| `OCR_ENGINE`          | `pytesseract`                             | `pytesseract` or `easyocr`   |
| `SAVE_SCREENSHOTS`    | `false`                                   | Persist screenshots to disk  |

## License

MIT
