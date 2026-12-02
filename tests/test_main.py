"""Tests de l'API. Le modèle est simulé : pas besoin d'Ollama pour les lancer (idéal en CI)."""

import httpx
from fastapi.testclient import TestClient

from app import main

client = TestClient(main.app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_chat_renvoie_la_reponse_du_modele(monkeypatch):
    monkeypatch.setattr(main, "ask_ollama", lambda message: f"Écho : {message}")
    response = client.post("/chat", json={"message": "Bonjour"})
    assert response.status_code == 200
    assert response.json()["reply"] == "Écho : Bonjour"


def test_chat_refuse_un_message_vide():
    response = client.post("/chat", json={"message": ""})
    assert response.status_code == 422


def test_chat_ollama_injoignable(monkeypatch):
    def panne(message):
        raise httpx.ConnectError("connexion refusée")

    monkeypatch.setattr(main, "ask_ollama", panne)
    response = client.post("/chat", json={"message": "Bonjour"})
    assert response.status_code == 502


def test_page_accueil():
    response = client.get("/")
    assert response.status_code == 200
    assert "Atelier IA" in response.text


def test_script_markdown_servi():
    response = client.get("/static/markdown.js")
    assert response.status_code == 200
    assert "renderMarkdown" in response.text
