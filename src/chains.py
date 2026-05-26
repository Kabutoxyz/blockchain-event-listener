"""Multi-chain WebSocket and RPC configuration for EVM chains."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ChainConfig:
    chain_id: int
    name: str
    rpc_url: str
    ws_url: str
    explorer_url: str
    native_token: str
    block_time_ms: int = 12000

    @property
    def explorer_api(self) -> str:
        return f"{self._api_base}/api"

    def __post_init__(self):
        apis = {
            1: "https://api.etherscan.io",
            8453: "https://api.basescan.org",
            42161: "https://api.arbiscan.io",
            10: "https://api-optimistic.etherscan.io",
            137: "https://api.polygonscan.com",
        }
        self._api_base = apis.get(self.chain_id, self.explorer_url)


# Chain registry
CHAINS: dict[str, ChainConfig] = {
    "ethereum": ChainConfig(
        chain_id=1,
        name="Ethereum Mainnet",
        rpc_url="https://ethereum-rpc.publicnode.com",
        ws_url="wss://ethereum-rpc.publicnode.com",
        explorer_url="https://etherscan.io",
        native_token="ETH",
        block_time_ms=12000,
    ),
    "base": ChainConfig(
        chain_id=8453,
        name="Base",
        rpc_url="https://mainnet.base.org",
        ws_url="wss://mainnet.base.org",
        explorer_url="https://basescan.org",
        native_token="ETH",
        block_time_ms=2000,
    ),
    "arbitrum": ChainConfig(
        chain_id=42161,
        name="Arbitrum One",
        rpc_url="https://arb1.arbitrum.io/rpc",
        ws_url="wss://arb1.arbitrum.io/ws",
        explorer_url="https://arbiscan.io",
        native_token="ETH",
        block_time_ms=250,
    ),
    "optimism": ChainConfig(
        chain_id=10,
        name="Optimism",
        rpc_url="https://mainnet.optimism.io",
        ws_url="wss://mainnet.optimism.io",
        explorer_url="https://optimistic.etherscan.io",
        native_token="ETH",
        block_time_ms=2000,
    ),
    "polygon": ChainConfig(
        chain_id=137,
        name="Polygon PoS",
        rpc_url="https://polygon-rpc.com",
        ws_url="wss://polygon-bor-rpc.publicnode.com",
        explorer_url="https://polygonscan.com",
        native_token="MATIC",
        block_time_ms=2000,
    ),
}


def get_chain(name: str) -> ChainConfig:
    name = name.lower()
    if name not in CHAINS:
        raise ValueError(f"Unknown chain '{name}'. Available: {', '.join(CHAINS)}")
    return CHAINS[name]


def list_chains() -> list[str]:
    return list(CHAINS.keys())


def get_chain_by_id(chain_id: int) -> Optional[ChainConfig]:
    for chain in CHAINS.values():
        if chain.chain_id == chain_id:
            return chain
    return None
