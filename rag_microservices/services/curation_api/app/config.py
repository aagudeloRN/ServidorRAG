from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    DB_NAME: str = Field(..., env="POSTGRES_DB")
    DB_USER: str = Field(..., env="POSTGRES_USER")
    DB_PASSWORD: str = Field(..., env="POSTGRES_PASSWORD")
    DB_HOST: str = Field("postgres", env="DB_HOST")
    DB_PORT: int = Field(5432, env="DB_PORT")
    CURATION_API_TOKEN: str | None = Field(None, env="CURATION_API_TOKEN")
    CURATION_API_KEYS: str | None = Field(None, env="CURATION_API_KEYS")

    model_config = SettingsConfigDict(case_sensitive=False, extra="allow")


@lru_cache
def get_settings() -> Settings:
    return Settings()
