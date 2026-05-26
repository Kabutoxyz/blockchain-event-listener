#!/usr/bin/env python3
"""CLI interface for blockchain-event-listener with listen, query, export, test subcommands."""

import argparse
import asyncio
import json
import sys
import logging

from src.chains import list_chains, get_chain
from src.filters import EventFilter, transfer_filter, get_topic
from src.decoder import decode_log
from src.handlers import create_handler_stack
from src.storage import EventStorage
from src.listener import EventListener, MultiChainListener, create_listener


def setup_logging(verbose: bool):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )


def cmd_listen(args):
    """Listen for blockchain events via WebSocket."""
    setup_logging(args.verbose)
    storage = EventStorage(args.db)

    handlers = create_handler_stack(
        console=True,
        file_path=args.log_file,
        webhook_url=args.webhook,
        telegram=args.telegram,
        verbose=args.verbose,
    )

    chains = args.chains.split(",") if args.chains else [args.chain]
    events = args.events.split(",") if args.events else ["Transfer"]
    addresses = args.addresses.split(",") if args.addresses else None

    if len(chains) == 1:
        listener = create_listener(
            chain_name=chains[0],
            event_names=events,
            addresses=addresses,
            handlers=handlers,
            storage=storage,
            from_block=args.from_block,
        )
        print(f"Listening on {chains[0]} for {', '.join(events)}...")
        print("Press Ctrl+C to stop.\n")
        asyncio.run(listener.start())
    else:
        multi = MultiChainListener()
        for chain_name in chains:
            listener = create_listener(
                chain_name=chain_name,
                event_names=events,
                addresses=addresses,
                handlers=handlers,
                storage=storage,
                from_block=args.from_block,
            )
            multi.add_listener(listener)
        print(f"Listening on {', '.join(chains)} for {', '.join(events)}...")
        print("Press Ctrl+C to stop.\n")
        asyncio.run(multi.start_all())


def cmd_query(args):
    """Query stored events."""
    storage = EventStorage(args.db)
    rows = storage.query(
        event_name=args.event,
        chain=args.chain,
        address=args.address,
        from_block=args.from_block,
        to_block=args.to_block,
        limit=args.limit,
    )

    if not rows:
        print("No events found.")
        return

    print(f"Found {len(rows)} event(s):\n")
    for row in rows:
        args_data = json.loads(row["args"]) if isinstance(row["args"], str) else row["args"]
        print(f"  [{row['chain']}] {row['event_name']} | block={row['block_number']} | tx={row['tx_hash'][:16]}...")
        print(f"    address: {row['address']}")
        print(f"    args: {json.dumps(args_data, indent=4)}")
        print()

    total = storage.count(chain=args.chain)
    print(f"Total events in DB: {total}")


def cmd_export(args):
    """Export events to JSON or CSV."""
    storage = EventStorage(args.db)
    kwargs = {}
    if args.event:
        kwargs["event_name"] = args.event
    if args.chain:
        kwargs["chain"] = args.chain
    if args.from_block:
        kwargs["from_block"] = args.from_block
    if args.to_block:
        kwargs["to_block"] = args.to_block
    kwargs["limit"] = args.limit

    if args.format == "csv":
        count = storage.export_csv(args.output, **kwargs)
    else:
        count = storage.export_json(args.output, **kwargs)
    print(f"Exported {count} events to {args.output}")


def cmd_test(args):
    """Test WebSocket connection to a chain and decode a recent event."""
    setup_logging(args.verbose)
    import websockets

    chain = get_chain(args.chain)
    print(f"Testing connection to {chain.name} ({chain.ws_url})...")

    async def run_test():
        try:
            async with websockets.connect(chain.ws_url, open_timeout=10, close_timeout=5) as ws:
                print("  ✓ WebSocket connected successfully")

                # Get latest block number
                await ws.send(json.dumps({
                    "jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []
                }))
                resp = json.loads(await ws.recv())
                block_num = int(resp["result"], 16)
                print(f"  ✓ Latest block: {block_num}")

                # Subscribe to Transfer events
                filt = transfer_filter(from_block=block_num - 5)
                await ws.send(json.dumps({
                    "jsonrpc": "2.0", "id": 2, "method": "eth_subscribe",
                    "params": ["logs", filt],
                }))
                resp = json.loads(await ws.recv())
                if "result" in resp:
                    print(f"  ✓ Subscription ID: {resp['result']}")
                    print("  Listening for 15 seconds for a Transfer event...")
                    try:
                        raw = await asyncio.wait_for(ws.recv(), timeout=15)
                        msg = json.loads(raw)
                        if "params" in msg:
                            event = decode_log(msg["params"]["result"], chain.name)
                            if event:
                                print(f"  ✓ Decoded event: {event.event_name}")
                                print(f"    args: {json.dumps(event.args, indent=4)}")
                    except asyncio.TimeoutError:
                        print("  ⚠ No events received in 15s (normal on mainnet). Test passed.")
                else:
                    print(f"  ✗ Subscribe failed: {resp.get('error')}")
        except Exception as e:
            print(f"  ✗ Connection failed: {e}")
            sys.exit(1)

    asyncio.run(run_test())
    print("\nTest complete!")


def main():
    parser = argparse.ArgumentParser(
        prog="blockchain-event-listener",
        description="Multi-chain EVM event listener with WebSocket support",
    )
    parser.add_argument("--db", default="events.db", help="SQLite database path")
    parser.add_argument("-v", "--verbose", action="store_true", help="Verbose output")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # listen
    p_listen = subparsers.add_parser("listen", help="Listen for blockchain events")
    p_listen.add_argument("-c", "--chain", default="ethereum", help="Chain name (default: ethereum)")
    p_listen.add_argument("--chains", help="Comma-separated chains for multi-chain mode")
    p_listen.add_argument("-e", "--events", default="Transfer", help="Comma-separated event names")
    p_listen.add_argument("-a", "--addresses", help="Comma-separated contract addresses to filter")
    p_listen.add_argument("--from-block", type=int, help="Start from block number")
    p_listen.add_argument("--log-file", help="Path to JSONL log file")
    p_listen.add_argument("--webhook", help="Webhook URL for POST notifications")
    p_listen.add_argument("--telegram", action="store_true", help="Enable Telegram notifications")
    p_listen.set_defaults(func=cmd_listen)

    # query
    p_query = subparsers.add_parser("query", help="Query stored events")
    p_query.add_argument("--event", help="Filter by event name")
    p_query.add_argument("--chain", help="Filter by chain")
    p_query.add_argument("--address", help="Filter by contract address")
    p_query.add_argument("--from-block", type=int, help="From block number")
    p_query.add_argument("--to-block", type=int, help="To block number")
    p_query.add_argument("--limit", type=int, default=50, help="Max results")
    p_query.set_defaults(func=cmd_query)

    # export
    p_export = subparsers.add_parser("export", help="Export events to file")
    p_export.add_argument("-o", "--output", default="export.json", help="Output file path")
    p_export.add_argument("-f", "--format", choices=["json", "csv"], default="json")
    p_export.add_argument("--event", help="Filter by event name")
    p_export.add_argument("--chain", help="Filter by chain")
    p_export.add_argument("--from-block", type=int)
    p_export.add_argument("--to-block", type=int)
    p_export.add_argument("--limit", type=int, default=1000)
    p_export.set_defaults(func=cmd_export)

    # test
    p_test = subparsers.add_parser("test", help="Test WebSocket connection to a chain")
    p_test.add_argument("-c", "--chain", default="ethereum", help="Chain to test")
    p_test.set_defaults(func=cmd_test)

    args = parser.parse_args()
    if not args.command:
        parser.print_help()
        sys.exit(1)
    args.func(args)


if __name__ == "__main__":
    main()
