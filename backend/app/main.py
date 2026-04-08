import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .database import Base, engine
from .routers import admin, public


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Cria as tabelas do banco na inicialização
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="Sistema de Rastreamento",
    description="API para gerenciamento de códigos de rastreio de pedidos Amazon",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/api/docs",
    redoc_url="/api/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(public.router)
app.include_router(admin.router)

# Serve o frontend como arquivos estáticos (deve ser o último para não sobrepor as rotas da API)
_frontend_dir = os.path.normpath(
    os.path.join(os.path.dirname(__file__), "..", "..", "frontend")
)
if os.path.isdir(_frontend_dir):
    app.mount("/", StaticFiles(directory=_frontend_dir, html=True), name="frontend")
