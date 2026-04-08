import sys
import os

# Adiciona a raiz do projeto ao path para importar o módulo backend
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from backend.app.main import app  # noqa: F401 — Vercel usa o objeto `app`
