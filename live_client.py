import asyncio
import websockets
import pyaudio
import wave
import io
import numpy as np
import time
import threading
from openwakeword.model import Model

# ==========================================
# CONFIG
# ==========================================

VPS_IP = "157.230.95.214"

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 1024

MIC_DEVICE = 1

THRESHOLD = 120
SILENCE_SECONDS = 1.0
INTERRUPT_THRESHOLD = 500   # absolute minimum RMS to ever trigger
INTERRUPT_RATIO = 5.0       # must be this many times louder than background
INTERRUPT_CHUNKS = 5        # consecutive chunks required (~320ms)

# ==========================================
# AUDIO ENGINE
# ==========================================

audio = pyaudio.PyAudio()
print("[*] Loading Wake Word Engine...")

wake_model = Model(
    wakeword_models=["hey_jarvis"]
)

WAKE_KEY = list(
    wake_model.models.keys()
)[0]

print("[+] Wake Word Ready")

def play_beep():

    duration = 0.18
    freq = 880
    t = np.linspace(0, duration, int(RATE * duration), endpoint=False)
    tone = (np.sin(2 * np.pi * freq * t) * 32767).astype(np.int16).tobytes()

    stream = audio.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=RATE,
        output=True
    )
    stream.write(tone)
    stream.stop_stream()
    stream.close()

def wait_for_wake_word():

    print(
        "\n[*] Listening for 'Hey Jarvis'..."
    )

    print("Opening wake-word microphone...")
    stream = audio.open(
        format=pyaudio.paInt16,
        channels=1,
        rate=16000,
        input=True,
        input_device_index=1,
        frames_per_buffer=1024
    )
    print("Wake-word microphone opened")
    while True:

        data = stream.read(
            1024,
            exception_on_overflow=False
        )

        pcm = np.frombuffer(
            data,
            dtype=np.int16
        )

        prediction = wake_model.predict(
            pcm
        )

        score = prediction.get(
            WAKE_KEY,
            0
        )

        if score > 0.5:

            print(
                f"\n[WAKE WORD] Detected ({score:.2f})"
            )

            stream.stop_stream()
            stream.close()

            return
    
# ==========================================
# PLAYBACK
# ==========================================

def play_audio(audio_bytes):
    """Play audio while listening for interruption.
    Returns True if the user interrupted, False if playback finished naturally."""

    stop_flag = threading.Event()
    interrupted = threading.Event()

    def _play():
        wav_io = io.BytesIO(audio_bytes)
        with wave.open(wav_io, "rb") as wf:
            stream = audio.open(
                format=audio.get_format_from_width(
                    wf.getsampwidth()
                ),
                channels=wf.getnchannels(),
                rate=wf.getframerate(),
                output=True
            )
            stream.write(b'\x00' * 2048)
            data = wf.readframes(1024)
            while data and not stop_flag.is_set():
                stream.write(data)
                data = wf.readframes(1024)
            stream.stop_stream()
            stream.close()

    def _listen():
        mic = audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=RATE,
            input=True,
            input_device_index=MIC_DEVICE,
            frames_per_buffer=CHUNK
        )

        # Sample background noise before Jarvis's voice starts
        background_samples = []
        for _ in range(6):
            data = mic.read(CHUNK, exception_on_overflow=False)
            pcm = np.frombuffer(data, dtype=np.int16).astype(np.float32)
            background_samples.append(np.sqrt(np.mean(pcm ** 2)))
        noise_floor = np.mean(background_samples)
        dynamic_threshold = max(INTERRUPT_THRESHOLD, noise_floor * INTERRUPT_RATIO)
        print(f"[*] Interrupt threshold: {dynamic_threshold:.0f} (noise floor: {noise_floor:.0f})")

        consecutive = 0
        while not stop_flag.is_set():
            data = mic.read(CHUNK, exception_on_overflow=False)
            pcm = np.frombuffer(data, dtype=np.int16).astype(np.float32)
            rms = np.sqrt(np.mean(pcm ** 2))
            if rms > dynamic_threshold:
                consecutive += 1
                if consecutive >= INTERRUPT_CHUNKS:
                    interrupted.set()
                    stop_flag.set()
            else:
                consecutive = 0

        mic.stop_stream()
        mic.close()

    pb = threading.Thread(target=_play)
    lt = threading.Thread(target=_listen, daemon=True)

    print("START PLAYBACK")
    lt.start()
    pb.start()
    pb.join()
    stop_flag.set()
    lt.join(timeout=1)

    if interrupted.is_set():
        print("[!] Interrupted")
    else:
        print("END PLAYBACK")

    return interrupted.is_set()

# ==========================================
# VAD RECORDING
# ==========================================

def record_until_silence():

    stream = audio.open(
        format=FORMAT,
        channels=CHANNELS,
        rate=RATE,
        input=True,
        input_device_index=MIC_DEVICE,
        frames_per_buffer=CHUNK
    )

    print("\n[*] Waiting for speech...")

    frames = []

    recording = False
    last_speech_time = None

    while True:

        data = stream.read(
            CHUNK,
            exception_on_overflow=False
        )

        pcm = np.frombuffer(
            data,
            dtype=np.int16
        )

        volume = np.abs(
            pcm
        ).mean()

        if not recording:

            if volume > THRESHOLD:

                print("[+] Speech detected")

                recording = True

                last_speech_time = time.time()

                frames.append(data)

        else:

            frames.append(data)

            if volume > THRESHOLD:

                last_speech_time = time.time()

            if (
                time.time()
                - last_speech_time
                > SILENCE_SECONDS
            ):

                print(
                    "[*] Speech ended"
                )

                break

    stream.stop_stream()
    stream.close()

    wav_buffer = io.BytesIO()

    wf = wave.open(
        wav_buffer,
        "wb"
    )

    wf.setnchannels(
        CHANNELS
    )

    wf.setsampwidth(
        audio.get_sample_size(
            FORMAT
        )
    )

    wf.setframerate(
        RATE
    )

    wf.writeframes(
        b"".join(frames)
    )

    wf.close()

    wav_buffer.seek(0)

    return wav_buffer.read()

# ==========================================
# CONVERSATION
# ==========================================

GOODBYE_PHRASES = [
    "thank you jarvis",
    "thanks jarvis",
    "goodbye jarvis",
    "bye jarvis",
    "that's all jarvis",
    "that will be all jarvis",
]

async def conversation_session():

    uri = f"ws://{VPS_IP}:8000/ws"

    try:

        async with websockets.connect(
            uri,
            max_size=20 * 1024 * 1024,
            ping_interval=None,
            close_timeout=10
        ) as ws:

            print("\n[*] Conversation started")

            while True:

                audio_bytes = record_until_silence()

                print(
                    "\n[*] Sending audio to Jarvis..."
                )

                await ws.send(audio_bytes)

                try:

                    transcript = await ws.recv()

                    print(f"\n[YOU]: {transcript}")

                    audio_response = await ws.recv()

                    print(
                        f"[*] Received "
                        f"{len(audio_response)} bytes"
                    )

                    print("[*] Jarvis speaking...")

                    was_interrupted = play_audio(audio_response)

                except websockets.exceptions.ConnectionClosedOK:

                    print("\n[*] Conversation ended")
                    break

                except websockets.exceptions.ConnectionClosedError as e:

                    print(f"\n[!] Connection lost: {e}")
                    break

                if any(
                    p in transcript.lower()
                    for p in GOODBYE_PHRASES
                ):

                    print(
                        "\n[*] Conversation ended"
                    )

                    break

                if was_interrupted:

                    print("\n[*] Listening...")
                    continue

    except Exception as e:

        print(f"\n[!] Session error: {e}")

# ==========================================
# MAIN
# ==========================================

async def main():

    print(
        "\n================================="
    )

    print(
        "         JARVIS CLIENT"
    )

    print(
        "================================="
    )

    try:

        while True:

            wait_for_wake_word()
            play_beep()

            await conversation_session()

    finally:

        audio.terminate()
        

# ==========================================
# START
# ==========================================

if __name__ == "__main__":

    asyncio.run(
        main()
    )