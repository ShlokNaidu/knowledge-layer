from pydantic_settings import BaseSettings, SettingsConfigDict

class ThresholdSettings(BaseSettings):
    min_similarity_score: float = 0.5
    min_reranker_score: float = -2.0
    min_confidence: float = 0.6
    max_redundancy_percentage: float = 0.8
    min_metadata_match: float = 0.7
    
    # Adaptive Chunking thresholds
    high_density_code_threshold: float = 0.4
    high_density_table_threshold: float = 0.3
    
    model_config = SettingsConfigDict(env_prefix="THRESHOLDS_", env_file=".env", extra="ignore")

threshold_settings = ThresholdSettings()
