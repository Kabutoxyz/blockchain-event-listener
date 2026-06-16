"""
Tests for EventListener.
"""
import unittest
from event_listener.listener import EventListener


class TestEventListener(unittest.TestCase):
    """Test event listener functionality."""
    
    def setUp(self):
        """Set up test fixtures."""
        self.listener = EventListener()
    
    def test_get_latest_block(self):
        """Test fetching latest block number."""
        block = self.listener.get_latest_block()
        self.assertIsInstance(block, int)
        self.assertGreater(block, 0)
    
    def test_get_logs(self):
        """Test fetching event logs."""
        # Use a known contract (USDT)
        logs = self.listener.get_logs(
            contract_address="0xdAC17F958D2ee523a2206206994597C13D831ec7",
            topic=EventListener.TRANSFER_TOPIC,
            from_block=self.listener.get_latest_block() - 10,
        )
        self.assertIsInstance(logs, list)


if __name__ == "__main__":
    unittest.main()
