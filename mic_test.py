import pyaudio

audio = pyaudio.PyAudio()

stream = audio.open(
    format=pyaudio.paInt16,
    channels=1,
    rate=16000,
    input=True,
    input_device_index=1,
    frames_per_buffer=1024
)

print("Listening...")

for i in range(50):
    data = stream.read(
        1024,
        exception_on_overflow=False
    )

    print(len(data))

stream.close()
audio.terminate()

print("Success")