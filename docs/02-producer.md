# Produce Streaming Data from Binance

## Overview
Setup a python connection to Binance websocket and pull continous stream of crypto currency data into a kafka Topic. The goal is to have a working stream of data flowing into kafka to practice administrative configurations.

## Architecture

<p align="center">
  <img src="" alt="producer" width="900">
</p>

## Required

Binance Websocket: wss://fstream.binance.com/market/stream?streams=btcusdt@kline_1m

## References

1. **Websocket Client Documentation**  
   https://websockets.readthedocs.io/en/stable/reference/asyncio/client.html

2. **Important Websocket Change Notice**
    https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/websocket-market-streams/Important-WebSocket-Change-Notice

3. 