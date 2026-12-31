from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session
from model_gateway import ModelGateway
from ..db import get_db
from ..auth import require_token
from ..services.eval import load_dataset, retrieval_eval, answer_eval

router = APIRouter(prefix='/api/v1/eval', tags=['eval'], dependencies=[Depends(require_token)])
_gw = ModelGateway()


class EvalBody(BaseModel):
    mode: str = 'all'  # retrieval / answer / all
    k: int = 5
    dataset: str = 'evals/dataset.yaml'


@router.post('/run')
def run_eval(body: EvalBody, db: Session = Depends(get_db)):
    ds = load_dataset(body.dataset)
    out = {}
    if body.mode in ('retrieval', 'all'):
        out['retrieval'] = retrieval_eval(db, _gw, ds.get('retrieval', []), body.k)
    if body.mode in ('answer', 'all'):
        out['answer'] = answer_eval(db, _gw, ds.get('answer', []))
    return out
