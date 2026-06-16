"""
Listener — Monitor blockchain events via RPC.
"""
import requests
import json
from typing import List, Dict, Optional
from datetime import datetime


class EventListener:
    """Listen to blockchain events from EVM-compatible chains."""
    
    # Common event signatures
    TRANSFER_TOPIC = "0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef"
    APPROVAL_TOPIC = "0x8c5be1e5ebec7d5bd14f71427d1e84f3dd0314c0f7b2291e5b200ac8c7c3b925"
    
    def __init__(self, rpc_url: str = "https://eth.llamarpc.com"):
        """Initialize listener with RPC endpoint.
        
        Args:
            rpc_url: Ethereum-compatible RPC endpoint URL.
        """
        self.rpc_url = rpc_url
        self.session = requests.Session()
    
    def get_latest_block(self) -> int:
        """Get the latest block number from the chain.
        
        Returns:
            Latest block number as integer.
        """
        payload = {
            "jsonrpc": "2.0",
            "method": "eth_blockNumber",
            "params": [],
            "id": 1,
        }
        resp = self.session.post(self.rpc_url, json=payload, timeout=10)
        result = resp.json()
        return int(result["result"], 16)
    
    def get_logs(
        self,
        contract_address: str,
        topic: Optional[str] = None,
        from_block: Optional[int] = None,
        to_block: Optional[int] = None,
    ) -> List[Dict]:
        """Fetch event logs from a contract.
        
        Args:
            contract_address: Contract address to monitor.
            topic: Event signature topic (optional).
            from_block: Start block (default: latest - 100).
            to_block: End block (default: latest).
        
        Returns:
            List of decoded event logs.
        """
        if from_block is None:
            from_block = self.get_latest_block() - 100
        if to_block is None:
            to_block = "latest"
        
        params = {
            "address": contract_address,
            "fromBlock": hex(from_block),
            "toBlock": hex(to_block) if isinstance(to_block, int) else to_block,
        }
        
        if topic:
            params["topics"] = [topic]
        
        payload = {
            "jsonrpc": "2.0",
            "method": "eth_getLogs",
            "params": [params],
            "id": 1,
        }
        
        resp = self.session.post(self.rpc_url, json=payload, timeout=30)
        result = resp.json()
        
        return result.get("result", [])
    
    def decode_transfer(self, log: Dict) -> Optional[Dict]:
        """Decode a Transfer event log.
        
        Args:
            log: Raw event log from eth_getLogs.
        
        Returns:
            Decoded transfer dict or None if invalid.
        """
        topics = log.get("topics", [])
        data = log.get("data", "0x")
        
        if len(topics) < 3:
            return None
        
        # Extract addresses from topics (indexed parameters)
        from_addr = "0x" + topics[1][-40:]
        to_addr = "0x" + topics[2][-40:]
        
        # Extract value from data (non-indexed parameter)
        value = int(data, 16) if data != "0x" else 0
        
        return {
            "from": from_addr,
            "to": to_addr,
            "value": value,
            "block": int(log.get("blockNumber", "0x0"), 16),
            "tx_hash": log.get("transactionHash", ""),
        }
