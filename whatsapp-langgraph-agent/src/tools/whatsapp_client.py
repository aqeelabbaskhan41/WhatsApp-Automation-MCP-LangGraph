"""WhatsApp bridge client — reads SQLite history and sends via Go REST API."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx

from src.config import settings


@dataclass
class WhatsAppMessage:
    id: str
    chat_jid: str
    sender: str
    content: str
    timestamp: datetime
    is_from_me: bool
    chat_name: str | None = None


class WhatsAppClient:
    def __init__(
        self,
        api_base: str | None = None,
        db_path: str | None = None,
    ) -> None:
        self.api_base = (api_base or settings.whatsapp_api_base_url).rstrip("/")
        self.db_path = Path(db_path or settings.messages_db_path).resolve()

    @staticmethod
    def normalize_recipient(value: str | None) -> str | None:
        """Accept +9230..., 9230..., or full JID and return a DB/API-friendly id."""
        if value is None:
            return None
        raw = value.strip()
        if not raw:
            return None
        if "@" in raw:
            return raw
        digits = "".join(ch for ch in raw if ch.isdigit())
        if not digits:
            return raw
        return f"{digits}@s.whatsapp.net"

    def _connect(self) -> sqlite3.Connection:
        if not self.db_path.exists():
            raise FileNotFoundError(
                f"messages.db not found at {self.db_path}. "
                "Start whatsapp-bridge and scan the QR code first."
            )
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def resolve_chat_jid(self, phone_or_jid: str) -> str | None:
        """Resolve phone/+phone/partial id to an existing chat_jid when possible."""
        normalized = self.normalize_recipient(phone_or_jid)
        if not normalized:
            return None
        digits = normalized.split("@", 1)[0]
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT jid FROM chats
                WHERE jid = ? OR jid LIKE ? OR jid LIKE ?
                ORDER BY last_message_time DESC
                LIMIT 1
                """,
                (normalized, f"%{digits}%", f"{digits}@%"),
            ).fetchone()
        return row["jid"] if row else normalized

    def list_recent_messages(self, limit: int = 20, chat_jid: str | None = None) -> list[WhatsAppMessage]:
        resolved = self.resolve_chat_jid(chat_jid) if chat_jid else None
        query = """
            SELECT m.id, m.chat_jid, m.sender, m.content, m.timestamp, m.is_from_me, c.name AS chat_name
            FROM messages m
            LEFT JOIN chats c ON c.jid = m.chat_jid
            WHERE (? IS NULL OR m.chat_jid = ? OR m.chat_jid LIKE ? OR m.sender LIKE ?)
            ORDER BY m.timestamp DESC
            LIMIT ?
        """
        like = f"%{resolved.split('@', 1)[0]}%" if resolved else None
        with self._connect() as conn:
            rows = conn.execute(query, (resolved, resolved, like, like, limit)).fetchall()
        return [self._row_to_message(r) for r in rows]

    def list_chats(self, limit: int = 30) -> list[dict[str, Any]]:
        query = """
            SELECT jid, name, last_message_time
            FROM chats
            ORDER BY last_message_time DESC
            LIMIT ?
        """
        with self._connect() as conn:
            rows = conn.execute(query, (limit,)).fetchall()
        return [dict(r) for r in rows]

    def get_messages_after(self, after_ts: datetime, limit: int = 50) -> list[WhatsAppMessage]:
        query = """
            SELECT m.id, m.chat_jid, m.sender, m.content, m.timestamp, m.is_from_me, c.name AS chat_name
            FROM messages m
            LEFT JOIN chats c ON c.jid = m.chat_jid
            WHERE m.timestamp > ?
            ORDER BY m.timestamp ASC
            LIMIT ?
        """
        with self._connect() as conn:
            rows = conn.execute(query, (after_ts.isoformat(sep=" "), limit)).fetchall()
        return [self._row_to_message(r) for r in rows]

    def send_message(self, recipient: str, message: str) -> dict[str, Any]:
        normalized = self.normalize_recipient(recipient) or recipient
        # Bridge send API wants digits or full JID; prefer digits for 1:1 chats.
        send_to = normalized.split("@", 1)[0] if normalized.endswith("@s.whatsapp.net") else normalized
        payload = {"recipient": send_to, "message": message}
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(f"{self.api_base}/send", json=payload)
            resp.raise_for_status()
            return resp.json()

    @staticmethod
    def _row_to_message(row: sqlite3.Row) -> WhatsAppMessage:
        ts = row["timestamp"]
        if isinstance(ts, str):
            try:
                timestamp = datetime.fromisoformat(ts)
            except ValueError:
                timestamp = datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
        else:
            timestamp = datetime.now()
        return WhatsAppMessage(
            id=row["id"],
            chat_jid=row["chat_jid"],
            sender=row["sender"],
            content=row["content"] or "",
            timestamp=timestamp,
            is_from_me=bool(row["is_from_me"]),
            chat_name=row["chat_name"],
        )
