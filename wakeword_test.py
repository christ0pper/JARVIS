import pyaudio
import numpy as np

from openwakeword.model import Model

CHUNK = 1280
RATE = 16000

audio = pyaudio.PyAudio()

stream = audio.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=RATE,
    input=True,
    input_device_index=1,
    frames_per_buffer=CHUNK
)

print("Loading wake word...")

model = Model(
    wakeword_models=["hey_jarvis"]
)

model_key = list(
    model.models.keys()
)[0]

print("Listening...")

while True:

    audio_data = stream.read(
        CHUNK,
        exception_on_overflow=False
    )

    pcm = np.frombuffer(
        audio_data,
        dtype=np.int16
    )

    prediction = model.predict(
        pcm
    )

    score = prediction.get(
        model_key,
        0
    )

    if score > 0.3:

        print(
            f"WAKE WORD DETECTED ({score:.2f})"
        )