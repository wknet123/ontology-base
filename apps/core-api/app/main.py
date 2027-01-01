from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
from .db import init_db
from . import seed as seed_mod
from .routers import health, domains, concepts, sources, search, stats, models, certify, alignments, graph, eval, query, semantic_rules


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    if settings.seed_demo:
        seed_mod.seed()
    yield


app = FastAPI(title='Ontology Base Core API', version='0.1.0', lifespan=lifespan)
origins = ['*'] if settings.cors_origins == '*' else [o.strip() for o in settings.cors_origins.split(',')]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=['*'], allow_headers=['*'])
app.include_router(health.router)
for r in (domains, concepts, sources, search, stats, models, certify, alignments, graph, eval, query, semantic_rules):
    app.include_router(r.router)


@app.get('/')
def root():
    return {'service': 'ontology-base core-api', 'docs': '/docs'}
