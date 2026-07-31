"""Entry point: interactive once-mode or poll-mode WhatsApp agent."""

from __future__ import annotations

import argparse
import sys
import time
from datetime import datetime, timezone

from src.config import settings
from src.graph.agent import build_agent
from src.tools.whatsapp_client import WhatsAppClient


def run_once(prompt: str) -> None:
    agent = build_agent()
    result = agent.invoke({"messages": [("user", prompt)]})
    messages = result.get("messages", [])
    if messages:
        print(messages[-1].content)


def run_poll() -> None:
    client = WhatsAppClient()
    agent = build_agent()
    seen: set[str] = set()
    last_ts = datetime.now(timezone.utc).replace(tzinfo=None)

    print(f"Polling every {settings.poll_interval_seconds}s (AUTO_REPLY={settings.auto_reply})")
    print("Press Ctrl+C to stop.")

    while True:
        try:
            new_msgs = client.get_messages_after(last_ts)
            for msg in new_msgs:
                last_ts = max(last_ts, msg.timestamp)
                if msg.id in seen:
                    continue
                seen.add(msg.id)

                if settings.ignore_own_messages and msg.is_from_me:
                    continue
                if settings.allowed_jids and msg.chat_jid not in settings.allowed_jids:
                    continue
                if not msg.content.strip():
                    continue

                print(f"\n← [{msg.chat_name or msg.sender}] {msg.content}")

                user_prompt = (
                    f"New WhatsApp message from {msg.chat_name or msg.sender} "
                    f"(chat_jid={msg.chat_jid}):\n{msg.content}\n\n"
                    "Draft a short helpful reply. "
                    + (
                        f"Then call send_whatsapp_message with recipient={msg.chat_jid}."
                        if settings.auto_reply
                        else "Do NOT send yet — only propose the reply text."
                    )
                )
                result = agent.invoke({"messages": [("user", user_prompt)]})
                reply = result["messages"][-1].content
                print(f"→ {reply}")

            time.sleep(settings.poll_interval_seconds)
        except KeyboardInterrupt:
            print("\nStopped.")
            sys.exit(0)
        except FileNotFoundError as e:
            print(f"Waiting for bridge DB: {e}")
            time.sleep(settings.poll_interval_seconds)
        except Exception as e:
            print(f"Error: {e}")
            time.sleep(settings.poll_interval_seconds)


def main() -> None:
    parser = argparse.ArgumentParser(description="WhatsApp LangGraph Agent")
    parser.add_argument("--mode", choices=["once", "poll"], default="once")
    parser.add_argument(
        "--prompt",
        default="List my recent WhatsApp chats and summarize the last few messages.",
    )
    args = parser.parse_args()

    if args.mode == "poll":
        run_poll()
    else:
        run_once(args.prompt)


if __name__ == "__main__":
    main()
