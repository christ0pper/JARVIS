import pyaudio

audio = pyaudio.PyAudio()

for i in range(audio.get_device_count()):
    try:
        info = audio.get_device_info_by_index(i)

        if info["maxInputChannels"] > 0:

            print(f"\nTesting device {i}: {info['name']}")

            stream = audio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=int(info["defaultSampleRate"]),
                input=True,
                input_device_index=i,
                frames_per_buffer=1024
            )

            print("SUCCESS")

            stream.close()

    except Exception as e:
        print(f"FAILED: {e}")

audio.terminate()