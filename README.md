# blockchain-event-listener

Listen to blockchain events in real-time. Monitor smart contracts, track transfers, and trigger webhooks.

## Installation

```bash
pip install -e .
```

## Usage

```bash
# Listen to Transfer events on a contract
event-listener monitor 0xContractAddress --event Transfer

# Filter by topic
event-listener monitor 0xContractAddress --topic 0xTransferSig

# Output as JSON
event-listener monitor 0xContractAddress --output json
```

## Features

- Real-time event monitoring via RPC
- Event signature parsing
- Webhook notifications
- Rich terminal output

## License

MIT
