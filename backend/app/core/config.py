import re
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: str
    jwt_secret: str = Field(min_length=32)
    token_minutes: int = 240
    frontend_origin: str = "http://localhost:3000"
    admin_email: str = ""
    admin_password: str = ""

    @field_validator("database_url")
    @classmethod
    def use_psycopg(cls, url: str) -> str:
        # Hosts give postgres:// or postgresql://, but this project uses the psycopg driver.
        return re.sub(r"^postgres(ql)?://", "postgresql+psycopg://", url)

    @field_validator("frontend_origin")
    @classmethod
    def no_trailing_slash(cls, origin: str) -> str:
        return origin.rstrip("/")  # browsers never send one, so it would block every request

settings = Settings()
