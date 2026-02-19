from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    DATABASE_URL: str = "postgresql+psycopg://medmon:medmon_pw@localhost:5432/medmon_db"

    class Config:
        env_file = ".env"


settings = Settings()
