from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    llm_model: str = "claude-sonnet-5-5"
    github_token: str = ""
    db_path: str = "data/ghinsight.db"
    max_rows: int = 200
    mock_llm: bool = False


settings = Settings()