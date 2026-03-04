from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql://marketplace:secret@localhost:5432/marketplace"
    jwt_secret: str = "404E635266556A586E3272357538782F413F44"
    jwt_access_ttl_minutes: int = 15
    jwt_refresh_ttl_days: int = 7
    order_rate_limit_minutes: int = 1

    class Config:
        env_file = ".env"


settings = Settings()