# WhatsApp LangGraph Agent

Personal WhatsApp automation agent built with LangGraph + OpenAI.
Talks to the local [WhatsApp MCP](../whatsapp-mcp) Go bridge (`http://localhost:8080`).

## Architecture

```
WhatsApp phone
    │  (linked device / QR)
    ▼
whatsapp-bridge (Go)  ──►  SQLite store  ◄──  agent tools (read)
    │  REST :8080
    ▼
LangGraph agent (this folder)  ──►  OpenAI  ──►  send reply via bridge
```

Keep `whatsapp-mcp` running separately. This agent does **not** replace the bridge —
it is your own AI layer on top of it.

## Prerequisites

1. Go bridge running and authenticated (QR scanned once)
2. OpenAI API key in `.env`

## Setup

```powershell
cd "whatsapp-langgraph-agent"
copy .env.example .env
# Edit .env and paste your OPENAI_API_KEY

uv sync
uv run python -m src.main
```

## Modes

- **poll** (default): watches SQLite / bridge for new inbound messages and auto-replies
- **once**: process a single chat / last message (good for testing)

## Safety

Start with `AUTO_REPLY=false` and `ALLOWED_CHAT_JIDS` set so the agent only
drafts replies until you trust it. Flip `AUTO_REPLY=true` when ready.
