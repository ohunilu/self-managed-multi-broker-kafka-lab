import websockets
import asyncio
import argparse
import json
from confluent_kafka import Producer
from datetime import datetime

parser = argparse.ArgumentParser()
parser.add_argument("--web_socket", default="wss://fstream.binance.com/market/stream?streams=btcusdt@kline_1m")
parser.add_argument("--bootstrap_servers", default="192.168.56.1:9092")
parser.add_argument("--topic", default="btcusdt")
args = parser.parse_args()

producer = Producer({"bootstrap.servers": args.bootstrap_servers})

async def streamer():
   async with websockets.connect(args.web_socket, ping_timeout=None, max_size=1048576) as websocket:
        headers = {"method": "SUBSCRIBE", "params": ["btcusdt@kline_1m"], "id": 1}
        await websocket.send(json.dumps(headers))
        while True:
            msg = await websocket.recv()
            kline_data = json.loads(msg)
            if 'result' in kline_data:
                continue
            data = kline_data['data']
            stick_data = data['k']
            dt_format = '%Y-%m-%d %H:%M:%S:%f'
            timestamp = datetime.fromtimestamp(data['E'] / 1000).strftime(dt_format)
            candle={'event_time':timestamp, 'open': stick_data["o"], 'close': stick_data["c"], 'high': stick_data["h"], 'low': stick_data["l"]}
            producer.produce(args.topic, json.dumps(candle).encode('utf-8'))
            producer.flush

asyncio.run(streamer())