#!/usr/bin/env python3
"""
CLI — Command-line interface for blockchain event monitoring.
"""
import json
import click
from rich.console import Console
from rich.table import Table
from .listener import EventListener

console = Console()


@click.command()
@click.argument("contract_address")
@click.option("--event", "-e", default="Transfer", help="Event type to monitor")
@click.option("--rpc", "-r", default="https://eth.llamarpc.com", help="RPC endpoint")
@click.option("--blocks", "-b", default=100, help="Number of blocks to scan")
@click.option("--output", "-o", type=click.Choice(["table", "json"]), default="table")
def main(contract_address, event, rpc, blocks, output):
    """Monitor blockchain events from a smart contract."""
    listener = EventListener(rpc_url=rpc)
    
    # Map event names to topics
    event_topics = {
        "Transfer": listener.TRANSFER_TOPIC,
        "Approval": listener.APPROVAL_TOPIC,
    }
    
    topic = event_topics.get(event)
    
    console.print(f"🔍 Scanning {contract_address[:10]}... for {event} events")
    console.print(f"   Blocks: last {blocks}")
    
    # Get logs
    from_block = listener.get_latest_block() - blocks
    logs = listener.get_logs(
        contract_address=contract_address,
        topic=topic,
        from_block=from_block,
    )
    
    if not logs:
        console.print("[yellow]No events found.[/yellow]")
        return
    
    # Decode events
    decoded = []
    for log in logs:
        if event == "Transfer":
            d = listener.decode_transfer(log)
            if d:
                decoded.append(d)
        else:
            decoded.append(log)
    
    if output == "json":
        console.print(json.dumps(decoded, indent=2))
        return
    
    # Display as table
    table = Table(title=f"📡 {event} Events", show_lines=True)
    table.add_column("#", style="dim", justify="right")
    table.add_column("From", style="cyan")
    table.add_column("To", style="green")
    table.add_column("Value", justify="right", style="yellow")
    table.add_column("Block", justify="right")
    table.add_column("TX Hash", style="dim")
    
    for i, d in enumerate(decoded[:50], 1):
        table.add_row(
            str(i),
            d.get("from", "")[:10] + "...",
            d.get("to", "")[:10] + "...",
            str(d.get("value", 0)),
            str(d.get("block", "")),
            d.get("tx_hash", "")[:16] + "...",
        )
    
    console.print(table)
    console.print(f"\n📊 Total: {len(decoded)} events")


if __name__ == "__main__":
    main()
