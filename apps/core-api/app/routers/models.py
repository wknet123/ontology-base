from fastapi import APIRouter, Depends
from model_gateway import ModelGateway
from ..auth import require_token

router = APIRouter(prefix='/api/v1/models', tags=['models'], dependencies=[Depends(require_token)])
_gw = ModelGateway()


@router.get('')
def config():
    c = _gw.cfg
    return {'llm': {'base_url': c.llm_base_url, 'model': c.llm_model},
            'embed': {'base_url': c.embed_base_url, 'model': c.embed_model, 'dim': c.embed_dim},
            'rerank': {'base_url': c.rerank_base_url, 'model': c.rerank_model}}


@router.get('/health')
def health():
    return _gw.health()
