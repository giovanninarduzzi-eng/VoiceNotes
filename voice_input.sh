#!/bin/bash

export PATH="/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
export DISPLAY="${DISPLAY:-:0}"
export DBUS_SESSION_BUS_ADDRESS="${DBUS_SESSION_BUS_ADDRESS:-unix:path=/run/user/$(id -u)/bus}"

AUDIO_TMP="/tmp/voice_input.wav"
VENV="$HOME/whisper-env"
MODELLO="${1:-base}"

if pgrep sox > /dev/null; then
    # Sox sta registrando: fermalo
    pkill sox
    notify-send "⏳ Voice Input" "Clicca dove vuoi scrivere... (2 secondi)" -t 2000
    sleep 2

    TESTO=$("$VENV/bin/python" - <<EOF
from faster_whisper import WhisperModel
model = WhisperModel("$MODELLO", device="cpu", compute_type="int8")
segments, _ = model.transcribe("$AUDIO_TMP", language="it")
print(" ".join(s.text.strip() for s in segments))
EOF
)

    echo "$TESTO" | xclip -selection clipboard
    notify-send "✅ Voice Input — Ctrl+V per incollare" "$TESTO" -t 6000
    xdotool type --clearmodifiers -- "$TESTO" 2>/dev/null || true

else
    # Inizia la registrazione
    rm -f "$AUDIO_TMP"
    notify-send "🎙️ Voice Input" "Registrazione... premi di nuovo la scorciatoia per fermare" -t 30000
    sox -d -r 16000 -c 1 "$AUDIO_TMP"
fi
