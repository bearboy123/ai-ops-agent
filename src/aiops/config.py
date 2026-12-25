"""Environment-backed application settings."""

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Configuration shared by the API, agent, and tools."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    llm_provider: str = "fake"
    azure_openai_endpoint: str = ""
    azure_openai_key: SecretStr = SecretStr("")
    azure_openai_deployment: str = ""
    azure_openai_api_version: str = "2024-06-01"
    prometheus_url: str = "http://prometheus:9090"
    loki_url: str = "http://loki:3100"
    max_agent_steps: int = 6
    allow_write_tools: bool = False
    copilot_url: str = "http://localhost:8081"
    k8s_mcp_url: str = ""
    agent_backend: str = "local"
    azure_ai_project_endpoint: str = ""