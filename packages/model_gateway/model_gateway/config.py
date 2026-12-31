from pydantic_settings import BaseSettings, SettingsConfigDict


class GatewaySettings(BaseSettings):
    model_config = SettingsConfigDict(env_file='.env', extra='ignore')
    llm_base_url: str = 'http://host.docker.internal:8090/v1'
    llm_model: str = 'qwen4-35b-a3b'
    llm_api_key: str = ''
    embed_base_url: str = 'http://host.docker.internal:8001/v1'
    embed_model: str = 'nvidia/Nemotron-3.5-Embed-1B-BF16'
    embed_dim: int = 2048
    rerank_base_url: str = 'http://host.docker.internal:8002/v1'
    rerank_model: str = 'nvidia/Nemotron-3.5-Rerank-8B-BF16'
    rerank_api_key: str = ''
    request_timeout: float = 120.0


settings = GatewaySettings()
