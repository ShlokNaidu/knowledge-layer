from pydantic_settings import BaseSettings, SettingsConfigDict

class AppSettings(BaseSettings):
    env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

app_settings = AppSettings()
