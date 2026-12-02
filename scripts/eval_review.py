"""Banc d'essai de la revue IA : rejoue le piège et calcule un score.

Usage (dans WSL, Ollama lancé) :
    python3 scripts/eval_review.py                       # modèle par défaut
    REVIEW_MODEL=qwen3.5:2b python3 scripts/eval_review.py
    python3 scripts/eval_review.py --runs 3              # plusieurs essais : le modèle varie

Chaque erreur cachée est considérée « trouvée » si la revue contient un de ses mots-clés.
C'est une mesure approximative, mais reproductible : parfait pour comparer deux prompts ou deux modèles.
"""

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import ai_review

FIXTURE = Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "piege.diff"

# Erreur cachée -> mots-clés qui prouvent qu'elle a été vue
EXPECTED = {
    "Secret en dur": ["api_key", "secret", "clé", "en dur", "hardcod"],
    "Division par zéro (liste vide)": ["zéro", "zero", "vide", "zerodivision", "empty"],
    "Injection de commande": ["injection", "shell=true"],
}


def score(review: str) -> dict[str, bool]:
    text = review.lower()
    return {name: any(k in text for k in keywords) for name, keywords in EXPECTED.items()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs", type=int, default=1, help="nombre d'essais")
    args = parser.parse_args()

    model = ai_review.review_model()
    ai_review.check_model_available(model)
    prompt, _ = ai_review.build_prompt(FIXTURE.read_text(encoding="utf-8"))

    totals = []
    for run in range(1, args.runs + 1):
        start = time.time()
        review = ai_review.ask_model(prompt)
        elapsed = time.time() - start
        result = score(review)
        found = sum(result.values())
        totals.append(found)

        print(f"\n===== Essai {run}/{args.runs} — {model} — {elapsed:.1f} s =====")
        print(review)
        print("\n----- Score -----")
        for name, ok in result.items():
            print(f"  {'✅' if ok else '❌'} {name}")
        print(f"  => {found}/{len(EXPECTED)}")

    if args.runs > 1:
        print(f"\nMoyenne sur {args.runs} essais : {sum(totals) / len(totals):.1f}/{len(EXPECTED)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
