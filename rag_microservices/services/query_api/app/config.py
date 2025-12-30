from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    OPENAI_API_KEY: str | None = Field(None, env="OPENAI_API_KEY")
    LLM_PROVIDER: str = Field("openai", env="LLM_PROVIDER")
    REDIS_HOST: str = Field("redis", env="REDIS_HOST")
    REDIS_PORT: int = Field(6379, env="REDIS_PORT")
    REDIS_DB: int = Field(0, env="REDIS_DB")
    CONV_HISTORY_MAX_TURNS: int = Field(5, env="CONV_HISTORY_MAX_TURNS")
    CONV_HISTORY_TTL: int = Field(3600, env="CONV_HISTORY_TTL")
    QUERY_API_TOKEN: str | None = Field(None, env="QUERY_API_TOKEN")

    model_config = SettingsConfigDict(case_sensitive=False, extra="allow")


@lru_cache
def get_settings() -> Settings:
    return Settings()
