import asyncio
import websockets

with open("test.wav", "rb") as f:
    payload = f.read()

async def main():

    uri = "ws://157.230.95.214:8000/ws"

    async with websockets.connect(uri, max_size=None) as ws:

        print("Connected")

        await ws.send(payload)

        response = await ws.recv()

        print("\nJARVIS:\n")
        print(response)

asyncio.run(main())