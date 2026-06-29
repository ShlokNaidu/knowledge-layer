from pydantic_settings import BaseSettings, SettingsConfigDict

class EmbeddingSettings(BaseSettings):
    provider: str = "openai"
    model_name: str = "text-embedding-3-small"
    openai_api_key: str = ""
    dimensions: int = 1536
    
    model_config = SettingsConfigDict(env_prefix="EMBEDDING_", env_file=".env", extra="ignore")

embedding_settings = EmbeddingSettings()
