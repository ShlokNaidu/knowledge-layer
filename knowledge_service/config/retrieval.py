from pydantic_settings import BaseSettings, SettingsConfigDict

class RetrievalSettings(BaseSettings):
    default_top_k: int = 10
    bm25_weight: float = 0.5
    dense_weight: float = 0.5
    rerank_top_n: int = 5
    reranker_preload: bool = False
    
    model_config = SettingsConfigDict(env_prefix="RETRIEVAL_", env_file=".env", extra="ignore")

retrieval_settings = RetrievalSettings()
