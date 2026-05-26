"""ABI decoder for EVM event logs — Transfer, Approval, Swap and custom events."""

from dataclasses import dataclass
from typing import Any, Optional
from web3 import Web3


@dataclass
class DecodedEvent:
    event_name: str
    chain: str
    block_number: int
    tx_hash: str
    log_index: int
    address: str
    args: dict
    raw_topics: list[str]
    raw_data: str

    def to_dict(self) -> dict:
        return {
            "event": self.event_name,
            "chain": self.chain,
            "block": self.block_number,
            "tx_hash": self.tx_hash,
            "log_index": self.log_index,
            "address": self.address,
            "args": self.args,
        }


# ABI fragments for known events
ERC20_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "from", "type": "address"},
            {"indexed": True, "name": "to", "type": "address"},
            {"indexed": False, "name": "value", "type": "uint256"},
        ],
        "name": "Transfer",
        "type": "event",
    },
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "owner", "type": "address"},
            {"indexed": True, "name": "spender", "type": "address"},
            {"indexed": False, "name": "value", "type": "uint256"},
        ],
        "name": "Approval",
        "type": "event",
    },
]

UNISWAP_V2_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "sender", "type": "address"},
            {"indexed": False, "name": "amount0In", "type": "uint256"},
            {"indexed": False, "name": "amount1In", "type": "uint256"},
            {"indexed": False, "name": "amount0Out", "type": "uint256"},
            {"indexed": False, "name": "amount1Out", "type": "uint256"},
            {"indexed": True, "name": "to", "type": "address"},
        ],
        "name": "Swap",
        "type": "event",
    },
]

UNISWAP_V3_ABI = [
    {
        "anonymous": False,
        "inputs": [
            {"indexed": True, "name": "sender", "type": "address"},
            {"indexed": True, "name": "recipient", "type": "address"},
            {"indexed": False, "name": "amount0", "type": "int256"},
            {"indexed": False, "name": "amount1", "type": "int256"},
            {"indexed": False, "name": "sqrtPriceX96", "type": "uint160"},
            {"indexed": False, "name": "liquidity", "type": "uint128"},
            {"indexed": False, "name": "tick", "type": "int24"},
        ],
        "name": "Swap",
        "type": "event",
    },
]


def _build_contract(address: str, abi: list) -> Any:
    return Web3().eth.contract(address=Web3.to_checksum_address(address), abi=abi)


# Pre-build decoders
_erc20 = _build_contract("0x0000000000000000000000000000000000000000", ERC20_ABI)
_uni_v2 = _build_contract("0x0000000000000000000000000000000000000000", UNISWAP_V2_ABI)
_uni_v3 = _build_contract("0x0000000000000000000000000000000000000000", UNISWAP_V3_ABI)

TOPIC_MAP: dict[str, tuple[str, Any]] = {}
# Build topic map from known event signatures using keccak
_transfer_sig = "Transfer(address,address,uint256)"
_approval_sig = "Approval(address,address,uint256)"
_swap_v2_sig = "Swap(address,uint256,uint256,uint256,uint256,address)"
_swap_v3_sig = "Swap(address,int256,int256,uint160,uint128,int24)"

TOPIC_MAP[Web3.keccak(text=_transfer_sig).hex()] = ("Transfer", _erc20)
TOPIC_MAP[Web3.keccak(text=_approval_sig).hex()] = ("Approval", _erc20)
TOPIC_MAP[Web3.keccak(text=_swap_v2_sig).hex()] = ("SwapV2", _uni_v2)
TOPIC_MAP[Web3.keccak(text=_swap_v3_sig).hex()] = ("SwapV3", _uni_v3)


def decode_log(log: dict, chain: str = "ethereum") -> Optional[DecodedEvent]:
    topics = log.get("topics", [])
    if not topics:
        return None

    topic0 = topics[0] if isinstance(topics[0], str) else topics[0].hex()
    if topic0.startswith("0x"):
        topic0 = topic0[2:]
    topic0 = topic0.lower()

    entry = TOPIC_MAP.get(topic0)
    if entry:
        name, contract = entry
        try:
            decoded = contract.events[name if name in ("Transfer", "Approval") else "Swap"]().process_log(log)
            args = {k: str(v) if isinstance(v, int) else v for k, v in decoded["args"].items()}
            return DecodedEvent(
                event_name=decoded["event"],
                chain=chain,
                block_number=log.get("blockNumber", 0),
                tx_hash=log.get("transactionHash", ""),
                log_index=log.get("logIndex", 0),
                address=log.get("address", ""),
                args=args,
                raw_topics=[str(t) for t in topics],
                raw_data=log.get("data", ""),
            )
        except Exception:
            pass

    return DecodedEvent(
        event_name=f"Unknown({topic0[:10]})",
        chain=chain,
        block_number=log.get("blockNumber", 0),
        tx_hash=log.get("transactionHash", ""),
        log_index=log.get("logIndex", 0),
        address=log.get("address", ""),
        args={"raw_data": log.get("data", "")},
        raw_topics=[str(t) for t in topics],
        raw_data=log.get("data", ""),
    )


def decode_logs(logs: list[dict], chain: str = "ethereum") -> list[DecodedEvent]:
    decoded = []
    for log in logs:
        result = decode_log(log, chain)
        if result:
            decoded.append(result)
    return decoded
