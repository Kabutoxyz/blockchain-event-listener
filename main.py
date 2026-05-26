#!/usr/bin/env python3
"""Blockchain Event Listener — Monitor on-chain events."""
import requests, json, sys, time
from datetime import datetime

RPC_URL = 'https://ethereum-rpc.publicnode.com'

def get_latest_block():
    """Get latest block number."""
    payload = {'jsonrpc': '2.0', 'method': 'eth_blockNumber', 'params': [], 'id': 1}
    try:
        resp = requests.post(RPC_URL, json=payload, timeout=10)
        result = resp.json().get('result', '0x0')
        return int(result, 16)
    except:
        return None

def get_block(block_num):
    """Get block details."""
    payload = {
        'jsonrpc': '2.0', 'method': 'eth_getBlockByNumber',
        'params': [hex(block_num), True], 'id': 1
    }
    try:
        resp = requests.post(RPC_URL, json=payload, timeout=10)
        return resp.json().get('result', {})
    except:
        return {}

def monitor_blocks(count=5):
    """Monitor recent blocks for large transfers."""
    latest = get_latest_block()
    if not latest:
        print("Cannot connect to RPC")
        return
    
    print(f"Monitoring blocks {latest-count+1} to {latest}\n")
    
    for block_num in range(latest - count + 1, latest + 1):
        block = get_block(block_num)
        if not block:
            continue
        
        txs = block.get('transactions', [])
        timestamp = int(block.get('timestamp', '0x0'), 16)
        dt = datetime.fromtimestamp(timestamp)
        
        large_txs = []
        for tx in txs:
            if isinstance(tx, dict):
                value = int(tx.get('value', '0x0'), 16)
                value_eth = value / 1e18
                if value_eth >= 10:  # Track txs > 10 ETH
                    large_txs.append({
                        'hash': tx.get('hash', '')[:16] + '...',
                        'from': tx.get('from', '')[:10] + '...',
                        'to': tx.get('to', '')[:10] + '...' if tx.get('to') else 'Contract Creation',
                        'value': value_eth,
                    })
        
        status = '🐋' if large_txs else '  '
        print(f"{status} Block {block_num} | {dt.strftime('%H:%M:%S')} | {len(txs)} txs")
        
        for tx in large_txs:
            print(f"    💰 {tx['value']:.2f} ETH | {tx['from']} → {tx['to']} | {tx['hash']}")
        
        time.sleep(0.5)

if __name__ == '__main__':
    count = int(sys.argv[1]) if len(sys.argv) > 1 else 5
    print(f"📡 Blockchain Event Listener")
    print(f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    monitor_blocks(count)
