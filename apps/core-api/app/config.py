from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://ontology:ontology-dev-pw@localhost:5433/ontology'
    redis_url: str = 'redis://localhost:6380/0'
    api_token: str = 'ontology-dev-token'
    auth_secret: str = 'change-me-auth-secret'
    seed_demo: bool = True
    cors_origins: str = '*'


settings = Settings()
