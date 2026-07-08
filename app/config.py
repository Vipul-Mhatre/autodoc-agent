from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    groq_api_key: str = ""
    groq_model: str = "mixtral-8x7b-32768"
    max_request_length: int = 5000
    min_request_length: int = 3
    cache_ttl_seconds: int = 3600
    max_retries: int = 3
    rate_limit_per_minute: int = 20
    log_level: str = "INFO"
    output_dir: str = "output"

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
