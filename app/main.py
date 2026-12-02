"""Atelier IA - API de chat qui parle à un modèle local via Ollama."""

import os
from pathlib import Path

import httpx
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

# Réglages modifiables par variables d'environnement (utile pour Docker et la CI)
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
MODEL = os.getenv("MODEL", "qwen3.5:2b")
TIMEOUT_S = float(os.getenv("OLLAMA_TIMEOUT", "120"))

SYSTEM_PROMPT = (
    "Tu es l'assistant de l'atelier. Réponds en français, "
    "de façon claire et concise."
)

STATIC_DIR = Path(__file__).parent / "static"

app = FastAPI(title="Atelier IA", version="0.2.0")
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    reply: str
    model: str


def ask_ollama(message: str) -> str:
    """Envoie une question au modèle et renvoie sa réponse texte."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": message},
        ],
        "stream": False,
        "think": False,  # désactive la « réflexion à voix haute » pour aller plus vite
    }
    response = httpx.post(f"{OLLAMA_URL}/api/chat", json=payload, timeout=TIMEOUT_S)
    response.raise_for_status()
    return response.json()["message"]["content"]


@app.get("/health")
def health() -> dict:
    """Utilisé par la CI/CD et Kubernetes pour savoir si l'appli est vivante."""
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> ChatResponse:
    try:
        reply = ask_ollama(request.message)
    except httpx.HTTPError as exc:
        raise HTTPException(status_code=502, detail=f"Ollama injoignable : {exc}") from exc
    return ChatResponse(reply=reply, model=MODEL)


@app.get("/")
def index() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")
