import pyaudio
import numpy as np
import wave
import io
import time

FORMAT = pyaudio.paInt16
CHANNELS = 1
RATE = 16000
CHUNK = 1024

# Tune these for your environment
THRESHOLD = 150
SILENCE_SECONDS = 2.5

audio = pyaudio.PyAudio()

stream = audio.open(
    format=FORMAT,
    channels=CHANNELS,
    rate=RATE,
    input=True,
    input_device_index=1,
    frames_per_buffer=CHUNK
)

print("Waiting for speech...")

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

    volume = np.abs(pcm).mean()

    # Uncomment for debugging
    # print(f"\rVolume: {int(volume)}", end="")

    if not recording:

        if volume > THRESHOLD:

            print("\nSpeech detected")

            recording = True
            last_speech_time = time.time()

            frames.append(data)

    else:

        frames.append(data)

        if volume > THRESHOLD:

            last_speech_time = time.time()

        if (
            time.time() - last_speech_time
            > SILENCE_SECONDS
        ):

            print(
                f"\nSilence detected for "
                f"{SILENCE_SECONDS} seconds"
            )

            break

stream.stop_stream()
stream.close()

wav_buffer = io.BytesIO()

wf = wave.open(
    wav_buffer,
    "wb"
)

wf.setnchannels(CHANNELS)

wf.setsampwidth(
    audio.get_sample_size(FORMAT)
)

wf.setframerate(RATE)

wf.writeframes(
    b"".join(frames)
)

wf.close()

audio.terminate()

with open("vad_test.wav", "wb") as f:
    f.write(wav_buffer.getvalue())

print(
    f"Saved vad_test.wav "
    f"({len(frames)} chunks)"
)