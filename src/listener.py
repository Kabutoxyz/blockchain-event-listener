"""WebSocket-based event listener for EVM chains."""

import asyncio
import json
import logging
import signal
from typing import Optional

import websockets

from .chains import ChainConfig, get_chain
from .decoder import DecodedEvent, decode_log
from .filters import EventFilter
from .handlers import EventHandler
from .storage import EventStorage

logger = logging.getLogger(__name__)


class EventListener:
    def __init__(
        self,
        chain: ChainConfig,
        filters: list[dict],
        handlers: Optional[list[EventHandler]] = None,
        storage: Optional[EventStorage] = None,
        reconnect_delay: float = 5.0,
        max_reconnect_delay: float = 60.0,
    ):
        self.chain = chain
        self.filters = filters
        self.handlers = handlers or []
        self.storage = storage
        self.reconnect_delay = reconnect_delay
        self.max_reconnect_delay = max_reconnect_delay
        self._running = False
        self._sub_id: Optional[int] = None
        self._msg_id = 0

    def _next_id(self) -> int:
        self._msg_id += 1
        return self._msg_id

    async def start(self):
        self._running = True
        delay = self.reconnect_delay
        while self._running:
            try:
                await self._connect_and_listen()
            except (websockets.ConnectionClosed, ConnectionError, OSError) as e:
                logger.warning(f"[{self.chain.name}] Connection lost: {e}. Reconnecting in {delay}s...")
                await asyncio.sleep(delay)
                delay = min(delay * 1.5, self.max_reconnect_delay)
            except Exception as e:
                logger.error(f"[{self.chain.name}] Unexpected error: {e}")
                if not self._running:
                    break
                await asyncio.sleep(delay)
                delay = min(delay * 2, self.max_reconnect_delay)
            else:
                delay = self.reconnect_delay

    async def _connect_and_listen(self):
        logger.info(f"[{self.chain.name}] Connecting to {self.chain.ws_url}...")
        async with websockets.connect(
            self.chain.ws_url,
            ping_interval=30,
            ping_timeout=10,
            close_timeout=5,
        ) as ws:
            logger.info(f"[{self.chain.name}] Connected. Subscribing to {len(self.filters)} filter(s)...")

            # Subscribe using eth_subscribe
            for filt in self.filters:
                msg = json.dumps({
                    "jsonrpc": "2.0",
                    "id": self._next_id(),
                    "method": "eth_subscribe",
                    "params": ["logs", filt],
                })
                await ws.send(msg)
                resp = json.loads(await ws.recv())
                if "result" in resp:
                    logger.info(f"[{self.chain.name}] Subscribed: {resp['result']}")
                    self._sub_id = resp["result"]
                elif "error" in resp:
                    logger.error(f"[{self.chain.name}] Subscribe error: {resp['error']}")
                    return

            logger.info(f"[{self.chain.name}] Listening for events...")
            async for raw_msg in ws:
                try:
                    msg = json.loads(raw_msg)
                    if "params" in msg and "result" in msg["params"]:
                        log = msg["params"]["result"]
                        await self._process_log(log)
                except json.JSONDecodeError:
                    logger.warning("Invalid JSON received")
                except Exception as e:
                    logger.error(f"Error processing message: {e}")

    async def _process_log(self, log: dict):
        event = decode_log(log, chain=self.chain.name)
        if not event:
            return
        logger.debug(f"Decoded: {event.event_name} blk={event.block_number}")

        if self.storage:
            self.storage.store(event)

        for handler in self.handlers:
            try:
                handler.handle(event)
            except Exception as e:
                logger.error(f"Handler error: {e}")

    def stop(self):
        self._running = False
        logger.info(f"[{self.chain.name}] Stop requested")


class MultiChainListener:
    def __init__(self):
        self._listeners: list[EventListener] = []
        self._tasks: list[asyncio.Task] = []

    def add_listener(self, listener: EventListener):
        self._listeners.append(listener)

    async def start_all(self):
        loop = asyncio.get_event_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, self.stop_all)

        self._tasks = [asyncio.create_task(l.start()) for l in self._listeners]
        logger.info(f"Started {len(self._tasks)} chain listener(s)")
        await asyncio.gather(*self._tasks, return_exceptions=True)

    def stop_all(self):
        for listener in self._listeners:
            listener.stop()


def create_listener(
    chain_name: str,
    event_names: list[str],
    addresses: Optional[list[str]] = None,
    handlers: Optional[list[EventHandler]] = None,
    storage: Optional[EventStorage] = None,
    from_block: Optional[int] = None,
) -> EventListener:
    chain = get_chain(chain_name)
    filt_builder = EventFilter()
    for name in event_names:
        filt_builder.add_event(name)
    if addresses:
        for addr in addresses:
            filt_builder.add_address(addr)
    if from_block is not None:
        filt_builder.from_block(from_block)

    return EventListener(
        chain=chain,
        filters=[filt_builder.build()],
        handlers=handlers,
        storage=storage,
    )
