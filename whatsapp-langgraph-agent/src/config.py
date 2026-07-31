from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    openai_api_key: str
    openai_model: str = "gpt-4o-mini"
    whatsapp_api_base_url: str = "http://localhost:8080/api"
    messages_db_path: str = "../whatsapp-mcp/whatsapp-bridge/store/messages.db"
    auto_reply: bool = False
    poll_interval_seconds: int = 5
    allowed_chat_jids: str = ""
    ignore_own_messages: bool = True
    agent_system_prompt: str = (
        "You are my personal WhatsApp assistant. Be concise, helpful, and match my usual tone."
    )

    @property
    def allowed_jids(self) -> set[str]:
        if not self.allowed_chat_jids.strip():
            return set()
        return {j.strip() for j in self.allowed_chat_jids.split(",") if j.strip()}


settings = Settings()
