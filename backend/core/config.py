from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    IS_PRODUCTION: str = "False"

    FRONTEND_URL: str = ""

    JWT_SECRET: str = "dev-secret-key"
    JWT_ALGORITHM: str = "HS256"

    DB_USER: str = "postgres"
    DB_PASSWORD: str = "password"
    DB_HOST: str = "localhost"
    DB_PORT: int = 5432
    DB_NAME: str = "myapp"

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379

    RABBITMQ_DEFAULT_USER: str = "guest"
    RABBITMQ_DEFAULT_PASS: str = "guest"
    RABBITMQ_HOST: str = "rabbitmq"
    RABBITMQ_PORT: int = 5672
    RABBITMQ_SCHEME: str = "amqp"

    PRICE_MONITOR_INTERVAL_SECONDS: int = 15
    OUTBOX_POLL_INTERVAL_SECONDS: float = 0.5
    PRICE_FETCH_TIMEOUT_SECONDS: int = 15

    @property
    def DATABASE_URL(self) -> str:
        return f"postgresql+asyncpg://{self.DB_USER}:{self.DB_PASSWORD}@{self.DB_HOST}:{self.DB_PORT}/{self.DB_NAME}"

    @property
    def RABBITMQ_URL(self) -> str:
        return f"{self.RABBITMQ_SCHEME}://{self.RABBITMQ_DEFAULT_USER}:{self.RABBITMQ_DEFAULT_PASS}@{self.RABBITMQ_HOST}:{self.RABBITMQ_PORT}/"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()