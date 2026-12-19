import websockets
import asyncio
import argparse
import json

parser = argparse.ArgumentParser()
parser.add_argument("--web_socket", default="wss://fstream.binance.com/market/stream?streams=btcusdt@kline_1m")
args = parser.parse_args()

async def streamer(web_socket):
   async with websockets.connect(web_socket, ping_timeout=None, max_size=10000000) as websocket:
        headers = {"method": "SUBSCRIBE", "params": ["btcusdt@kline_1m"], "id": 1}
        await websocket.send(json.dumps(headers))
        while True:
            msg = await websocket.recv()
            data = json.loads(msg)
            print(data)


asyncio.run(streamer(args.web_socket))