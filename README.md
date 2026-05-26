# blockchain-event-listener

Multi-chain WebSocket-based event listener for EVM-compatible blockchains. Monitor ERC-20 Transfer, ERC-721 Transfer, Uniswap Swap, and custom events in real-time across Ethereum, Base, Arbitrum, Optimism, and Polygon.

## Features

- **Multi-chain support**: Ethereum, Base, Arbitrum, Optimism, Polygon
- **Real-time WebSocket subscriptions** with automatic reconnection
- **ABI decoding**: Transfer, Approval, Swap (V2 & V3), and unknown events
- **Event filtering**: By event type, contract address, block range
- **Multiple output handlers**: Console, file (JSONL), webhook POST, Telegram notifications
- **SQLite storage**: Persistent event storage with query and export (JSON/CSV)
- **CLI interface**: `listen`, `query`, `export`, `test` subcommands

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Listen for Transfer events on Ethereum
```bash
python cli.py listen -c ethereum -e Transfer
```

### Listen with contract address filter
```bash
python cli.py listen -c ethereum -e Transfer -a 0xdAC17F958D2ee523a2206206994597C13D831ec7
```

### Multi-chain listening
```bash
python cli.py listen --chains ethereum,base,arbitrum -e Transfer,Swap
```

### With file logging and Telegram
```bash
python cli.py listen -c ethereum -e Transfer --log-file events.jsonl --telegram
```

### Query stored events
```bash
python cli.py query --event Transfer --chain ethereum --limit 20
```

### Export events
```bash
python cli.py export -o events.json -f json --event Transfer
python cli.py export -o events.csv -f csv --chain ethereum
```

### Test connection
```bash
python cli.py test -c ethereum
```

## Architecture

```
src/
├── __init__.py      # Package exports
├── chains.py        # Multi-chain RPC/WebSocket configs
├── filters.py       # Event filter builder with topic encoding
├── decoder.py       # ABI decoder for event logs
├── handlers.py      # Output handlers (console, file, webhook, Telegram)
├── storage.py       # SQLite event storage with query interface
└── listener.py      # WebSocket listener with reconnection logic
cli.py               # CLI entry point
```

## Supported Events

| Event | Topic |
|-------|-------|
| `Transfer(address,address,uint256)` | ERC-20/721 transfers |
| `Approval(address,address,uint256)` | ERC-20 approvals |
| `Swap(address,uint256,uint256,uint256,uint256,address)` | Uniswap V2 |
| `Swap(address,int256,int256,uint160,uint128,int24)` | Uniswap V3 |

## Environment Variables

- `TELEGRAM_BOT_TOKEN` — Telegram bot token for notifications
- `TELEGRAM_CHAT_ID` — Telegram chat ID for notifications

## License

MIT
