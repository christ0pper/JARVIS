# JARVIS Voice Assistant

A real-world voice assistant built on a distributed architecture — your laptop handles wake word detection, microphone capture, and audio playback, while a cloud VPS runs speech recognition, AI reasoning, and text-to-speech.

---

## Architecture

```
Laptop (Voice Terminal)          VPS (Cloud Brain)
─────────────────────            ─────────────────
Wake Word Detection         →    FastAPI WebSocket
Microphone Capture          →    Whisper STT
VAD (silence detection)     →    Hermes AI Agent
Interrupt Detection         →    Piper TTS
Audio Playback              ←    WAV Response
```

**Laptop:** Windows, Python 3.13, PyAudio, openWakeWord  
**VPS:** Ubuntu 24.04, FastAPI, faster-whisper, Piper TTS, Hermes Agent

---

## Features

- **Wake word** — "Hey Jarvis" detected locally via openWakeWord, no cloud needed
- **Voice activity detection** — energy-based VAD, stops recording after 1s of silence
- **Conversation mode** — keeps WebSocket open across turns, Jarvis remembers the session context
- **Barge-in / interrupt** — speak during Jarvis's response to cut it off and ask something new
- **Adaptive interrupt threshold** — samples room noise at the start of each response, ignores background noise
- **Goodbye detection** — say "Thank you Jarvis" or "Goodbye Jarvis" to end the session
- **Persistent Hermes session** — AI model stays loaded in memory between queries (no cold start per question)

---

## Flow

```
"Hey Jarvis"
     ↓
Wake word fires → beep
     ↓
Record until silence
     ↓
WebSocket → VPS
     ↓
Whisper transcribes audio
     ↓
Hermes generates response
     ↓
Piper synthesizes voice
     ↓
WAV streamed back → playback
     ↓
(repeat until "Thank you Jarvis")
     ↓
Back to wake word listening
```

---

## Project Structure

```
JARVIS/
├── live_client.py      # Main client — wake word, VAD, WebSocket, playback
├── wakeword_test.py    # Isolated wake word detection test
├── vad_record.py       # VAD recording test
├── vad_test.py         # VAD threshold tuning
├── mic_test.py         # Microphone sanity check
├── mic_level.py        # Live mic level monitor
├── mic_scan.py         # Scan available microphone devices
├── list_devices.py     # List all PyAudio devices with indices
├── threshold.py        # Interactive threshold calibration
├── record_test.py      # Raw recording test
└── test_client.py      # WebSocket send/receive test
```

**VPS** (`/root/jarvis-server/`):
```
server.py               # FastAPI WebSocket server
hermes_serve.py         # Persistent Hermes worker process
```

---

## Client Setup (Laptop)

**Requirements**
```
pyaudio
numpy
websockets
openwakeword
```

**Install**
```bash
pip install pyaudio numpy websockets openwakeword
```

**Find your microphone device index**
```bash
python list_devices.py
```

Set `MIC_DEVICE` in [live_client.py](live_client.py) to match your microphone index.

**Run**
```bash
python live_client.py
```

---

## Server Setup (VPS)

**Requirements**
```
fastapi
uvicorn
faster-whisper
piper-tts
hermes_cli (Hermes Agent)
```

**Install**
```bash
pip install fastapi uvicorn faster-whisper piper-tts
```

**Piper voice model** — download to `/root/.hermes/cache/piper-voices/`:
```
en_US-joe-medium.onnx
en_US-joe-medium.onnx.json
```

**Run**
```bash
cd /root/jarvis-server
uvicorn server:app --host 0.0.0.0 --port 8000
```

---

## Configuration

All tunable values are at the top of [live_client.py](live_client.py):

| Variable | Default | Description |
|----------|---------|-------------|
| `VPS_IP` | `157.230.95.214` | VPS address |
| `MIC_DEVICE` | `1` | PyAudio input device index |
| `THRESHOLD` | `120` | VAD speech detection threshold |
| `SILENCE_SECONDS` | `1.0` | Seconds of silence before recording stops |
| `INTERRUPT_THRESHOLD` | `500` | Minimum RMS to trigger barge-in |
| `INTERRUPT_RATIO` | `5.0` | How many times louder than background to interrupt |
| `INTERRUPT_CHUNKS` | `5` | Consecutive loud chunks required (~320ms) |

---

## Latency Profile

Measured on current hardware:

| Stage | Time |
|-------|------|
| Whisper STT (small) | ~3–10s |
| Hermes inference | ~7s |
| Piper TTS | ~2s |
| **Total** | **~12–20s** |

**To reduce latency:** replace Hermes with a cloud API (Claude, GPT) to drop inference from ~7s to ~1s.

---

## Roadmap

- [x] Wake word detection
- [x] VAD recording
- [x] WebSocket audio pipeline
- [x] Whisper STT
- [x] Hermes AI
- [x] Piper TTS
- [x] Conversation mode with context
- [x] Goodbye detection
- [x] Barge-in / interrupt
- [x] Persistent Hermes session
- [ ] Cloud API for lower latency
- [ ] Streaming TTS (speak as it thinks)
- [ ] Persistent memory across sessions
- [ ] Tool integrations (weather, calendar, search)
