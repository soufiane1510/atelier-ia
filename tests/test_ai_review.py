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


def test_verification_appelee_seulement_si_problemes(monkeypatch):
    appels = []

    def faux_modele(prompt):
        appels.append(prompt)
        return "- 🔴 critique — problème" if len(appels) == 1 else "✅ Aucun problème important détecté."

    monkeypatch.setattr(ai_review, "ask_model", faux_modele)
    revue, _ = ai_review.review_diff("+ x = 1", verify=True)
    assert len(appels) == 2  # passe 1 + passe 2
    assert "vérificateur" in appels[1]
    assert "Aucun problème" in revue


def test_pas_de_verification_si_aucun_probleme(monkeypatch):
    appels = []
    monkeypatch.setattr(ai_review, "ask_model", lambda p: appels.append(p) or "✅ Aucun problème important détecté.")
    ai_review.review_diff("+ x = 1", verify=True)
    assert len(appels) == 1


def test_compte_des_fausses_alertes():
    assert eval_review.count_issues("- 🔴 a\n- 🟠 b\ntexte\n- 🟡 c") == 3
    assert eval_review.count_issues("✅ Aucun problème important détecté.") == 0


def test_score_du_banc_essai():
    revue = "🔴 Injection de commande via shell=True. 🟠 API_KEY en dur. 🟡 Division par zéro si liste vide."
    assert all(eval_review.score(revue).values())
    assert not any(eval_review.score("✅ Aucun problème important détecté.").values())
