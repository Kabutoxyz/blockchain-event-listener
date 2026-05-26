"""Blockchain Event Listener — multi-chain EVM event monitoring."""

from .chains import ChainConfig, CHAINS, get_chain, list_chains, get_chain_by_id
from .filters import EventFilter, get_topic, transfer_filter, approval_filter
from .decoder import DecodedEvent, decode_log, decode_logs
from .handlers import EventHandler, ConsoleHandler, FileHandler, WebhookHandler, TelegramHandler, create_handler_stack
from .storage import EventStorage
from .listener import EventListener, MultiChainListener, create_listener

__version__ = "1.0.0"
__all__ = [
    "ChainConfig", "CHAINS", "get_chain", "list_chains", "get_chain_by_id",
    "EventFilter", "get_topic", "transfer_filter", "approval_filter",
    "DecodedEvent", "decode_log", "decode_logs",
    "EventHandler", "ConsoleHandler", "FileHandler", "WebhookHandler", "TelegramHandler", "create_handler_stack",
    "EventStorage",
    "EventListener", "MultiChainListener", "create_listener",
]
