from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    database_url: str = 'postgresql+psycopg://ontology:ontology-dev-pw@localhost:5433/ontology'
    core_api_url: str = 'http://localhost:3101'
    api_token: str = 'ontology-dev-token'
    feishu_app_id: str = ''
    feishu_app_secret: str = ''


settings = Settings()
