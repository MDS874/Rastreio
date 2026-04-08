from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Database
    database_url: str = "sqlite:///./tracking.db"

    # JWT
    secret_key: str = "CHANGE_THIS_KEY_IN_PRODUCTION_MINIMUM_32_CHARACTERS_LONG"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480  # 8 hours

    # RapidAPI — Correios
    rapidapi_key: str = ""
    rapidapi_host: str = "correios-rastreamento-de-encomendas.p.rapidapi.com"
    rapidapi_url: str = (
        "https://correios-rastreamento-de-encomendas.p.rapidapi.com/track"
    )

    # CORS
    cors_origins: list[str] = ["*"]


settings = Settings()
