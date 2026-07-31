"""LangGraph tools wrapping the WhatsApp client."""

from __future__ import annotations

from langchain_core.tools import tool

from src.tools.whatsapp_client import WhatsAppClient

_client = WhatsAppClient()


@tool
def list_chats(limit: int = 20) -> str:
    """List recent WhatsApp chats with JID and name."""
    chats = _client.list_chats(limit=limit)
    if not chats:
        return "No chats found."
    lines = []
    for c in chats:
        lines.append(f"- {c.get('name') or 'Unknown'} | jid={c.get('jid')} | last={c.get('last_message_time')}")
    return "\n".join(lines)


@tool
def list_messages(chat_jid: str | None = None, limit: int = 15) -> str:
    """List recent WhatsApp messages for a chat.

    chat_jid accepts full JID (9230...@s.whatsapp.net), phone with +, or digits only.
    """
    messages = _client.list_recent_messages(limit=limit, chat_jid=chat_jid)
    if not messages:
        return "No messages found."
    lines = []
    for m in reversed(messages):
        who = "ME" if m.is_from_me else (m.chat_name or m.sender)
        lines.append(
            f"[{m.timestamp:%Y-%m-%d %H:%M}] chat={m.chat_jid} ({who}) {m.content}"
        )
    return "\n".join(lines)


@tool
def send_whatsapp_message(recipient: str, message: str) -> str:
    """Send a WhatsApp text message. recipient can be +9230..., 9230..., or a JID."""
    result = _client.send_message(recipient, message)
    return str(result)
