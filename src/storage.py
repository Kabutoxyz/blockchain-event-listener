"""SQLite-based event storage with query interface."""

import sqlite3
import json
from datetime import datetime, timezone
from typing import Optional

from .decoder import DecodedEvent


class EventStorage:
    def __init__(self, db_path: str = "events.db"):
        self.db_path = db_path
        self._init_db()

    def _init_db(self):
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_name TEXT NOT NULL,
                    chain TEXT NOT NULL,
                    block_number INTEGER NOT NULL,
                    tx_hash TEXT NOT NULL,
                    log_index INTEGER NOT NULL,
                    address TEXT NOT NULL,
                    args TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    UNIQUE(tx_hash, log_index, chain)
                )
            """)
            conn.execute("CREATE INDEX IF NOT EXISTS idx_block ON events(block_number)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_event ON events(event_name)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_chain ON events(chain)")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_address ON events(address)")

    def store(self, event: DecodedEvent) -> bool:
        try:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT OR IGNORE INTO events (event_name, chain, block_number, tx_hash, log_index, address, args, timestamp) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        event.event_name,
                        event.chain,
                        event.block_number,
                        event.tx_hash,
                        event.log_index,
                        event.address,
                        json.dumps(event.args),
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
            return True
        except sqlite3.Error:
            return False

    def query(
        self,
        event_name: Optional[str] = None,
        chain: Optional[str] = None,
        address: Optional[str] = None,
        from_block: Optional[int] = None,
        to_block: Optional[int] = None,
        limit: int = 100,
    ) -> list[dict]:
        conditions, params = [], []
        if event_name:
            conditions.append("event_name = ?")
            params.append(event_name)
        if chain:
            conditions.append("chain = ?")
            params.append(chain)
        if address:
            conditions.append("address = ?")
            params.append(address.lower())
        if from_block is not None:
            conditions.append("block_number >= ?")
            params.append(from_block)
        if to_block is not None:
            conditions.append("block_number <= ?")
            params.append(to_block)

        where = " WHERE " + " AND ".join(conditions) if conditions else ""
        sql = f"SELECT * FROM events{where} ORDER BY block_number DESC LIMIT ?"
        params.append(limit)

        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            rows = conn.execute(sql, params).fetchall()
        return [dict(row) for row in rows]

    def count(self, chain: Optional[str] = None) -> int:
        if chain:
            with sqlite3.connect(self.db_path) as conn:
                return conn.execute("SELECT COUNT(*) FROM events WHERE chain=?", (chain,)).fetchone()[0]
        with sqlite3.connect(self.db_path) as conn:
            return conn.execute("SELECT COUNT(*) FROM events").fetchone()[0]

    def export_json(self, path: str, **query_kwargs) -> int:
        rows = self.query(**query_kwargs)
        with open(path, "w") as f:
            json.dump(rows, f, indent=2)
        return len(rows)

    def export_csv(self, path: str, **query_kwargs) -> int:
        import csv
        rows = self.query(**query_kwargs)
        if not rows:
            return 0
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=rows[0].keys())
            writer.writeheader()
            writer.writerows(rows)
        return len(rows)

    def get_latest_block(self, chain: str) -> Optional[int]:
        with sqlite3.connect(self.db_path) as conn:
            row = conn.execute("SELECT MAX(block_number) FROM events WHERE chain=?", (chain,)).fetchone()
            return row[0] if row and row[0] else None
