"""Event handlers: webhook POST, file logging, console output, Telegram notification."""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Optional

import requests

from .decoder import DecodedEvent

logger = logging.getLogger(__name__)


class EventHandler:
    def handle(self, event: DecodedEvent) -> None:
        raise NotImplementedError


class ConsoleHandler(EventHandler):
    def __init__(self, verbose: bool = False):
        self.verbose = verbose

    def handle(self, event: DecodedEvent) -> None:
        ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
        value = event.args.get("value", event.args.get("amount0", ""))
        if isinstance(value, str) and value.isdigit():
            value = f"{int(value) / 1e18:.4f}" if int(value) > 10**15 else value
        from_addr = event.args.get("from", event.args.get("sender", ""))[:10]
        to_addr = event.args.get("to", event.args.get("recipient", ""))[:10]
        print(f"[{ts}] [{event.chain}] {event.event_name} | {from_addr}..→{to_addr}.. | val={value} | blk={event.block_number}")
        if self.verbose:
            print(f"  tx: {event.tx_hash}")
            print(f"  args: {json.dumps(event.args, indent=2)}")


class FileHandler(EventHandler):
    def __init__(self, path: str = "events.jsonl"):
        self.path = path

    def handle(self, event: DecodedEvent) -> None:
        record = event.to_dict()
        record["timestamp"] = datetime.now(timezone.utc).isoformat()
        with open(self.path, "a") as f:
            f.write(json.dumps(record) + "\n")


class WebhookHandler(EventHandler):
    def __init__(self, url: str, timeout: int = 10):
        self.url = url
        self.timeout = timeout

    def handle(self, event: DecodedEvent) -> None:
        payload = {
            "event": event.to_dict(),
            "timestamp": datetime.now(timezone.utc).isoformat(),
        }
        try:
            resp = requests.post(self.url, json=payload, timeout=self.timeout)
            if resp.status_code >= 400:
                logger.warning(f"Webhook returned {resp.status_code}")
        except requests.RequestException as e:
            logger.error(f"Webhook error: {e}")


class TelegramHandler(EventHandler):
    def __init__(self, bot_token: Optional[str] = None, chat_id: Optional[str] = None):
        self.bot_token = bot_token or os.environ.get("TELEGRAM_BOT_TOKEN", "")
        self.chat_id = chat_id or os.environ.get("TELEGRAM_CHAT_ID", "")

    def handle(self, event: DecodedEvent) -> None:
        if not self.bot_token or not self.chat_id:
            logger.debug("Telegram credentials not set, skipping")
            return
        value = event.args.get("value", "")
        if isinstance(value, str) and value.isdigit() and int(value) > 10**15:
            value = f"{int(value) / 1e18:.4f}"
        msg = (
            f"🔔 *{event.event_name}*\n"
            f"Chain: `{event.chain}`\n"
            f"Block: `{event.block_number}`\n"
            f"From: `{event.args.get('from', 'N/A')[:12]}...`\n"
            f"To: `{event.args.get('to', 'N/A')[:12]}...`\n"
            f"Value: `{value}`\n"
            f"[TX](https://etherscan.io/tx/{event.tx_hash})"
        )
        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        try:
            requests.post(url, json={"chat_id": self.chat_id, "text": msg, "parse_mode": "Markdown"}, timeout=10)
        except requests.RequestException as e:
            logger.error(f"Telegram error: {e}")


def create_handler_stack(
    console: bool = True,
    file_path: Optional[str] = None,
    webhook_url: Optional[str] = None,
    telegram: bool = False,
    verbose: bool = False,
) -> list[EventHandler]:
    handlers: list[EventHandler] = []
    if console:
        handlers.append(ConsoleHandler(verbose=verbose))
    if file_path:
        handlers.append(FileHandler(path=file_path))
    if webhook_url:
        handlers.append(WebhookHandler(url=webhook_url))
    if telegram:
        handlers.append(TelegramHandler())
    return handlers
