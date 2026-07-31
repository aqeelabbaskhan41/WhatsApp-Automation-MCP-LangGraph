"""LangGraph ReAct agent for WhatsApp automation."""

from __future__ import annotations

from langgraph.prebuilt import create_react_agent
from langchain_openai import ChatOpenAI

from src.config import settings
from src.tools import list_chats, list_messages, send_whatsapp_message


def build_agent():
    llm = ChatOpenAI(
        model=settings.openai_model,
        api_key=settings.openai_api_key,
        temperature=0.4,
    )
    tools = [list_chats, list_messages, send_whatsapp_message]
    return create_react_agent(
        llm,
        tools,
        prompt=settings.agent_system_prompt,
    )
