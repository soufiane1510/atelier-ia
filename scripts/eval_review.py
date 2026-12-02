"""Banc d'essai de la revue IA : double score sur deux fichiers de test.

  1. piege.diff  : 3 erreurs cachées      -> combien sont TROUVÉES ?   (objectif 3/3)
  2. propre.diff : code correct            -> combien de FAUSSES ALERTES ? (objectif 0)

Usage (dans WSL, Ollama lancé) :
    python3 scripts/eval_review.py --runs 3              # avec vérification (2 passes)
    python3 scripts/eval_review.py --runs 3 --no-verify  # sans vérification (1 passe)
    REVIEW_MODEL=qwen3.5:2b python3 scripts/eval_review.py

Mesure approximative (mots-clés et comptage des 🔴🟠🟡), mais reproductible :
parfait pour comparer deux prompts, deux modèles ou deux modes.
"""

import argparse
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_review

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"

# Erreur cachée -> mots-clés qui prouvent qu'elle a été vue
EXPECTED = {
    "Secret en dur": ["api_key", "secret", "clé", "en dur", "hardcod"],
    "Division par zéro (liste vide)": ["zéro", "zero", "vide", "zerodivision", "empty"],
    "Injection de commande": ["injection", "shell=true"],
}

ISSUE = re.compile(r"[🔴🟠🟡]")


def score(review: str) -> dict[str, bool]:
    text = review.lower()
    return {name: any(k in text for k in keywords) for name, keywords in EXPECTED.items()}


def count_issues(review: str) -> int:
    """Nombre de problèmes signalés (chaque ligne avec 🔴, 🟠 ou 🟡 compte pour un)."""
    return sum(1 for line in review.splitlines() if ISSUE.search(line))


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1, help="nombre d'essais")
    parser.add_argument("--no-verify", action="store_true", help="désactive la 2e passe")
    parser.add_argument("--quiet", action="store_true", help="n'affiche pas le texte des revues")
    args = parser.parse_args()

    model = ai_review.review_model()
    verify = not args.no_verify
    ai_review.check_model_available(model)
    piege = (FIXTURES / "piege.diff").read_text(encoding="utf-8")
    propre = (FIXTURES / "propre.diff").read_text(encoding="utf-8")
    mode = "2 passes (vérification)" if verify else "1 passe"

    found_totals, false_totals, durations = [], [], []
    for run in range(1, args.runs + 1):
        start = time.time()
        review_piege, _ = ai_review.review_diff(piege, verify)
        review_propre, _ = ai_review.review_diff(propre, verify)
        durations.append(time.time() - start)

        result = score(review_piege)
        found, false_alerts = sum(result.values()), count_issues(review_propre)
        found_totals.append(found)
        false_totals.append(false_alerts)

        print(f"\n===== Essai {run}/{args.runs} — {model} — {mode} — {durations[-1]:.0f} s =====")
        if not args.quiet:
            print("\n--- Revue du PIÈGE ---\n" + review_piege)
            print("\n--- Revue du CODE PROPRE ---\n" + review_propre)
        print("\n--- Score ---")
        for name, ok in result.items():
            print(f"  {'✅' if ok else '❌'} {name}")
        print(f"  Erreurs trouvées : {found}/{len(EXPECTED)}")
        print(f"  Fausses alertes sur le code propre : {false_alerts}")

    n = len(found_totals)
    print(f"\n===== BILAN sur {n} essai(s) — {model} — {mode} =====")
    print(f"  Erreurs trouvées (moyenne)  : {sum(found_totals) / n:.1f}/{len(EXPECTED)}   (objectif 3)")
    print(f"  Fausses alertes (moyenne)   : {sum(false_totals) / n:.1f}       (objectif 0)")
    print(f"  Durée par essai (moyenne)   : {sum(durations) / n:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
