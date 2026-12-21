# Phase 5 - Complete Desktop Experience

## Interface States

The desktop window exposes the following states:

- Initializing
- Ready
- Listening for Hey Arc
- Wake word detected
- Recording
- Processing
- Searching online
- Speaking
- Error
- Paused
- Stopped

Each state has a distinct status indicator color and message.

## Controls

- Start Listening
- Stop Listening
- Mute and Unmute
- Microphone selection
- Wake-word enable/disable
- Wake-word threshold
- Input volume
- Speech volume
- Speech speed
- Preferred language
- Automatic listening
- Online research preference
- Sign in/sign out
- Saved conversation history
- Open Chrome search

## Interaction Flow

1. Initialize the desktop application.
2. Detect a configured Hey Arc model.
3. Start local listening.
4. Detect the wake phrase locally.
5. Announce wake detection and begin question recording.
6. Transcribe the question through the existing Backend.
7. Send the text to the existing chatbot and RAG/search workflow.
8. Display the answer and source citations.
9. Speak the answer through Windows SAPI.
10. Return to listening.

## Languages

The desktop UI supports `auto`, English, Hindi, and Kannada through the existing Backend language and voice services.

## Persistence

Settings are saved locally in `Desktop-Assistant/data/settings.json`. Authentication tokens are stored separately under `Desktop-Assistant/data/desktop_auth.json` and are never displayed in chat history.

## Startup Behavior

The `ASSISTANT_AUTO_LISTEN` environment value and persisted automatic-listening setting control startup listening. Automatic system startup is not silently added to Windows registry or startup folders.
