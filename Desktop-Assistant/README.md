# CampusAI Desktop Voice Assistant

Standalone Python wake-word assistant using **openWakeWord** that connects to the FastAPI backend independently of the web browser.

## Key Privacy & Behavior Rules
- Starts listening automatically when launched by the project server; use **Stop Listening** to turn the microphone off.
- Processes microphone frames **locally** for wake-word detection and never records or transmits audio before wake-word activation.
- Shows a visible status indicator (`Stopped`, `Listening`, `Recording`, `Processing`, `Speaking`).
- While the assistant is running, the wake word works across applications on this Windows PC. It does not enable access from other devices or the internet.

## Setup & Running
1. Ensure the FastAPI backend is running on `http://127.0.0.1:8000`.
2. Double-click `start_desktop_assistant.bat` in the project root, or run:
   ```powershell
   cd Desktop-Assistant
   .\.venv\Scripts\python.exe main.py
   ```

## Customizing the Wake Word
Set optional environment variables in `Backend/.env`:
- `WAKE_WORD_NAME=Hey ARC`
- `WAKE_WORD_MODEL_PATH=` (optional path to a custom `.onnx` wake-word model; by default, `Hey ARC` loads `Desktop-Assistant/models/hey_arc.onnx`)
- `ASSISTANT_AUTO_LISTEN=true` (set to `false` to require clicking **Start Listening**)

The project does not include a trained `Hey ARC` model. Add the compatible `.onnx` file at `Desktop-Assistant/models/hey_arc.onnx` or set `WAKE_WORD_MODEL_PATH` in `Backend/.env`. Until then, the assistant will report a setup error instead of using the unrelated `hey_jarvis` model.
- `WAKE_WORD_THRESHOLD=0.5`
