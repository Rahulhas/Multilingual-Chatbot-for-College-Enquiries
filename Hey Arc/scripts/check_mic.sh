#!/usr/bin/env bash
set -euo pipefail
source "${VENV_DIR:-$HOME/.venvs/hey_arc}/bin/activate"
python -c "
import pyaudio
p = pyaudio.PyAudio()
print('Total devices:', p.get_device_count())
for i in range(p.get_device_count()):
    info = p.get_device_info_by_index(i)
    if info.get('maxInputChannels', 0) > 0:
        print(f\"  [{i}] {info['name']} (in={info['maxInputChannels']}, sr={int(info['defaultSampleRate'])})\")
p.terminate()
"
