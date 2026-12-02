"""Tests du script de revue IA (sans modèle ni GitHub)."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import ai_review
import eval_review


def test_prompt_contient_le_diff():
    prompt, truncated = ai_review.build_prompt("+ print('hello')")
    assert "+ print('hello')" in prompt
    assert truncated is False


def test_long_diff_tronque():
    long_diff = "x" * (ai_review.MAX_DIFF_CHARS + 500)
    prompt, truncated = ai_review.build_prompt(long_diff)
    assert truncated is True
    assert "diff tronqué" in prompt


def test_diff_avec_accolades_ne_casse_pas_le_prompt():
    prompt, _ = ai_review.build_prompt('+ d = {"a": 1}')
    assert '{"a": 1}' in prompt


def test_modele_absent_message_clair(monkeypatch):
    monkeypatch.setattr(ai_review, "http_json", lambda *a, **k: {"models": [{"name": "autre:1b"}]})
    with pytest.raises(ai_review.ReviewError, match="ollama pull qwen3.5:4b"):
        ai_review.check_model_available("qwen3.5:4b")


def test_modele_present(monkeypatch):
    monkeypatch.setattr(ai_review, "http_json", lambda *a, **k: {"models": [{"name": "qwen3.5:4b"}]})
    ai_review.check_model_available("qwen3.5:4b")  # ne lève pas d'erreur


def test_score_du_banc_essai():
    revue = "🔴 Injection de commande via shell=True. 🟠 API_KEY en dur. 🟡 Division par zéro si liste vide."
    assert all(eval_review.score(revue).values())
    assert not any(eval_review.score("✅ Aucun problème important détecté.").values())
