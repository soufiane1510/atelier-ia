"""Tests du script de revue IA (sans modèle ni GitHub)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import ai_review


def test_prompt_contient_le_diff():
    prompt, truncated = ai_review.build_prompt("+ print('hello')")
    assert "+ print('hello')" in prompt
    assert truncated is False


def test_long_diff_tronque():
    long_diff = "x" * (ai_review.MAX_DIFF_CHARS + 500)
    prompt, truncated = ai_review.build_prompt(long_diff)
    assert truncated is True
    assert "diff tronqué" in prompt
    assert len(prompt) < len(long_diff) + len(ai_review.PROMPT)
