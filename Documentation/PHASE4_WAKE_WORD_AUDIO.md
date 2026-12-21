# Phase 4 - Wake-Word Detection and Audio Processing

## Local Wake Detection

The desktop listener continuously processes 16 kHz mono 80 ms PCM frames with openWakeWord. Wake-word inference, cooldown, microphone frames, and repeated activation suppression remain local to the desktop process.

## Activation Lifecycle

1. Start or auto-start listening.
2. Verify the selected microphone input.
3. Load the configured Hey Arc ONNX model.
4. Process local frames without uploading or recording raw audio.
5. Suppress activations within a configurable 2-second cooldown.
6. Enter recording state after activation.
7. Capture until silence or the 10-second maximum.
8. Send only the resulting question WAV to the existing Backend STT endpoint.
9. Send the recognized text to the existing `/api/chat` endpoint.
10. Return to listening after processing or an error.

## Controls

- Start Listening and Stop Listening.
- Mute and Unmute; muted audio frames are discarded before enqueueing.
- Microphone selection by input-device index/name.
- Wake-word threshold in settings.
- Input volume adjustment before WAV encoding.
- Automatic listening and wake-word enable/disable.
- Preferred language remains synchronized with Backend chat requests.

## Error Recovery

- Missing microphones and denied/busy devices produce explicit setup errors.
- Microphone stream failures enter a paused retry state and retry with exponential delay up to 10 seconds.
- Stop Listening cancels retries immediately.
- Wake-word model loading errors do not fall back to another wake phrase.
- Speech recognition/backend failures are reported without uploading raw microphone audio continuously.

## Privacy

No raw audio is persisted or transmitted during local listening. Raw question audio exists in memory only after detection and is sent once to the authenticated or guest Backend STT route. Signed-in transcript persistence is controlled by the existing Backend; guest usage is not associated with a database account.
