# Phase 9 - Settings, Configuration, and User Experience

## Persisted Desktop Settings

Desktop settings are saved atomically in `Desktop-Assistant/data/settings.json`:

- Wake-word enable/disable
- Wake-word threshold
- Microphone device
- Input volume
- Speech volume
- Speech speed
- Preferred language
- Automatic listening
- Online research preference
- Transcript privacy policy
- Raw-audio privacy policy
- Startup preference marker

Invalid values are clamped or normalized. Raw microphone recording storage is always disabled.

## Environment Defaults

The desktop `.env.example` includes placeholders for:

- Backend URL
- Automatic listening
- Wake-word name/model/threshold
- Preferred language
- Input volume
- Speech volume
- Speech speed

API keys, passwords, database credentials, user IDs, and JWT tokens are not included or stored in settings.

## Settings UI

The Tkinter Settings window provides:

- Microphone selection
- Wake threshold
- Input volume
- Speech volume
- Speech speed
- Preferred language
- Wake-word enable/disable
- Automatic listening
- Online research preference
- Raw-audio privacy notice
- Application startup description

The application saves settings immediately and applies threshold, microphone, input volume, and speech settings to the running listener.

## Startup Behavior

Automatic listening is configurable and restored on application start. Windows OS startup registration is not silently enabled. It requires an explicit future installer or launcher approval rather than being changed by the application settings panel.

## Privacy

Settings do not store raw audio. The desktop listener processes wake-word frames in memory and keeps post-wake question WAV data in memory only for STT. Signed-in transcript persistence remains controlled by the existing authenticated Backend.
