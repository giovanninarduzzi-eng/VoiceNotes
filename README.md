# VoiceNotes

App desktop per registrare e trascrivere audio con OpenAI Whisper (faster-whisper), con interfaccia grafica tkinter.

## Funzionalità
- Registrazione audio dal microfono
- Trascrizione automatica in italiano con Whisper
- Scelta del modello (tiny, base, small, medium)
- Lista trascrizioni con ricerca
- Copia testo, salvataggio PDF, invio email
- Riproduzione audio

## Requisiti di sistema
```
sudo apt install python3-tk python3-venv sox xclip xdotool
```

## Installazione

```bash
python3 -m venv whisper-env
source whisper-env/bin/activate
pip install -r requirements.txt
```

## Avvio

```bash
source whisper-env/bin/activate
python VoiceNotes/app.py
```

## Scorciatoia vocale globale (Linux)

Lo script `voice_input.sh` permette di dettare testo ovunque tramite scorciatoia da tastiera:
- Prima pressione → inizia registrazione
- Seconda pressione → ferma, trascrive e copia negli appunti

Aggiungilo come scorciatoia personalizzata in Impostazioni → Tastiera con il comando:
```
bash /path/to/voice_input.sh
```
