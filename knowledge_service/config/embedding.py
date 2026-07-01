from pydantic_settings import BaseSettings, SettingsConfigDict

class EmbeddingSettings(BaseSettings):
    provider: str = "sentence_transformers"
    model_name: str = "BAAI/bge-base-en-v1.5"
    dimensions: int = 768
    embedding_preload: bool = True
    
    model_config = SettingsConfigDict(env_prefix="EMBEDDING_", env_file=".env", extra="ignore")

embedding_settings = EmbeddingSettings()
