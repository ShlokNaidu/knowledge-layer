from pydantic_settings import BaseSettings, SettingsConfigDict

class DatabaseSettings(BaseSettings):
    host: str = "localhost"
    port: int = 5432
    user: str = "postgres"
    password: str = "postgres"
    db_name: str = "knowledge_db"
    
    @property
    def async_database_uri(self) -> str:
        return f"postgresql+asyncpg://{self.user}:{self.password}@{self.host}:{self.port}/{self.db_name}"
    
    model_config = SettingsConfigDict(env_prefix="DB_", env_file=".env", extra="ignore")

db_settings = DatabaseSettings()
