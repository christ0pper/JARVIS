import pyaudio
import numpy as np

audio = pyaudio.PyAudio()

stream = audio.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=16000,
    input=True,
    input_device_index=1,
    frames_per_buffer=1024
)

while True:

    data = stream.read(
        1024,
        exception_on_overflow=False
    )

    pcm = np.frombuffer(
        data,
        dtype=np.int16
    )

    volume = np.abs(pcm).mean()

    print(
        f"\rVolume: {int(volume)}",
        end=""
    )