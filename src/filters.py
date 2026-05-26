"""Event filter builder with topic encoding, address filtering, block range management."""

from web3 import Web3
from typing import Optional


# Standard event signatures
EVENT_SIGNATURES = {
    "Transfer": "Transfer(address,address,uint256)",
    "Approval": "Approval(address,address,uint256)",
    "ApprovalForAll": "ApprovalForAll(address,address,bool)",
    "Swap": "Swap(address,uint256,uint256,uint256,uint256,address)",
    "Sync": "Sync(uint112,uint112)",
    "Mint": "Mint(address,uint256,uint256)",
    "Burn": "Burn(address,uint256,uint256,address)",
    "Deposit": "Deposit(address,uint256)",
    "Withdrawal": "Withdrawal(address,uint256)",
}


def compute_topic(signature: str) -> str:
    return Web3.keccak(text=signature).hex()


def get_topic(event_name: str) -> str:
    if event_name in EVENT_SIGNATURES:
        return compute_topic(EVENT_SIGNATURES[event_name])
    return compute_topic(event_name)


class EventFilter:
    def __init__(self):
        self._topics: list[Optional[list[str]]] = []
        self._addresses: list[str] = []
        self._from_block: Optional[int] = None
        self._to_block: Optional[int] = None

    def add_event(self, event_name_or_sig: str) -> "EventFilter":
        topic = get_topic(event_name_or_sig)
        if self._topics:
            self._topics[0].append(topic)
        else:
            self._topics = [[topic]]
        return self

    def set_topic(self, position: int, values: list[str]) -> "EventFilter":
        while len(self._topics) <= position:
            self._topics.append(None)
        self._topics[position] = values
        return self

    def add_address(self, address: str) -> "EventFilter":
        checksum = Web3.to_checksum_address(address)
        self._addresses.append(checksum)
        return self

    def set_block_range(self, from_block: Optional[int], to_block: Optional[int]) -> "EventFilter":
        self._from_block = from_block
        self._to_block = to_block
        return self

    def from_block(self, block: int) -> "EventFilter":
        self._from_block = block
        return self

    def to_block(self, block: int) -> "EventFilter":
        self._to_block = block
        return self

    def build(self) -> dict:
        params: dict = {"topics": self._topics}
        if self._addresses:
            params["address"] = self._addresses if len(self._addresses) > 1 else self._addresses[0]
        if self._from_block is not None:
            params["fromBlock"] = hex(self._from_block)
        if self._to_block is not None:
            params["toBlock"] = hex(self._to_block)
        return params


def transfer_filter(
    token_address: Optional[str] = None,
    from_address: Optional[str] = None,
    to_address: Optional[str] = None,
    from_block: Optional[int] = None,
    to_block: Optional[int] = None,
) -> dict:
    topic0 = get_topic("Transfer")
    topics = [topic0]
    if from_address:
        topics.append(Web3.to_checksum_address(from_address))
    else:
        topics.append(None)
    if to_address:
        topics.append(Web3.to_checksum_address(to_address))
    else:
        topics.append(None)

    result: dict = {"topics": topics}
    if token_address:
        result["address"] = Web3.to_checksum_address(token_address)
    if from_block is not None:
        result["fromBlock"] = hex(from_block)
    if to_block is not None:
        result["toBlock"] = hex(to_block)
    return result


def approval_filter(token_address: Optional[str] = None, from_block: Optional[int] = None) -> dict:
    result: dict = {"topics": [get_topic("Approval")]}
    if token_address:
        result["address"] = Web3.to_checksum_address(token_address)
    if from_block is not None:
        result["fromBlock"] = hex(from_block)
    return result


def erc721_transfer_filter(
    collection_address: Optional[str] = None,
    from_block: Optional[int] = None,
) -> dict:
    return transfer_filter(token_address=collection_address, from_block=from_block)
