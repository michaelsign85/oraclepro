import json

from websockets.asyncio.client import connect


async def stream_ticks(asset_symbol: str):
    """Read public market data for the simulator without a trading credential."""
    url = "wss://api.derivws.com/trading/v1/options/ws/public"
    async with connect(url, open_timeout=10, close_timeout=3) as socket:
        await socket.send(json.dumps({"ticks": asset_symbol, "subscribe": 1}))
        async for raw_message in socket:
            message = json.loads(raw_message)
            if message.get("error"):
                raise RuntimeError("A Deriv rejeitou a assinatura de preços.")
            tick = message.get("tick")
            if tick:
                yield {"symbol": tick.get("symbol"), "price": tick.get("quote"), "time": tick.get("epoch")}
