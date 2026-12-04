# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Vue d'ensemble

Atelier IA : une API de chat FastAPI qui parle à un modèle local servi par **Ollama** (qui tourne sous Windows ; le dev se fait dans WSL en réseau « mirrored », donc `localhost:11434` atteint Ollama). Le dépôt contient aussi un script de **revue de code IA** des pull requests, exécuté sur un runner GitHub auto-hébergé (le PC de l'atelier).

Tout le projet (code, commentaires, messages, noms de tests, commits) est en **français** : garder cette convention.

## Commandes

```bash
source .venv/bin/activate              # venv local (Python 3.13 en CI)
pip install -r requirements-dev.txt    # fastapi, uvicorn, httpx + pytest, ruff

ruff check .                           # lint (pas de config : règles par défaut)
pytest -v                              # tous les tests (aucun besoin d'Ollama)
pytest tests/test_ai_review.py::test_long_diff_tronque -v   # un seul test

uvicorn app.main:app --reload          # lancer l'API en dev (port 8000)
docker compose up -d --build           # lancer en conteneur (PORT, MODEL, OLLAMA_URL, TAG configurables)

# Banc d'essai de la revue IA (nécessite Ollama et le modèle installé)
python3 scripts/eval_review.py --runs 3              # 2 passes (trouver + vérifier)
python3 scripts/eval_review.py --runs 3 --no-verify  # 1 passe
REVIEW_MODEL=qwen3.5:2b python3 scripts/eval_review.py
```

La CI (`.github/workflows/ci.yml`) exécute exactement `ruff check .` puis `pytest -v`, puis construit l'image Docker et vérifie `/health`.

## Architecture

### API (`app/`)
- `app/main.py` : tout le backend. Routes `/health`, `POST /chat` (→ `ask_ollama`, erreurs httpx converties en 502), `/` (sert `static/index.html`) et `/static`. Config via variables d'environnement : `OLLAMA_URL`, `MODEL` (défaut `qwen3.5:2b`), `OLLAMA_TIMEOUT`. Les appels Ollama utilisent `/api/chat` avec `stream: False` et `think: False`.
- `app/static/` : front en HTML/JS pur, sans build ; `markdown.js` expose `renderMarkdown` pour afficher les réponses.
- Les tests simulent le modèle en remplaçant `main.ask_ollama` via `monkeypatch` : conserver ce point d'injection pour que la CI tourne sans Ollama.

### Revue IA des PR (`scripts/`)
- `scripts/ai_review.py` : **bibliothèque standard uniquement** (urllib, pas de httpx/requests) car il tourne directement sur le runner sans installation. Flux : vérifie qu'Ollama répond et que le modèle est installé → passe 1 (`PROMPT`, trouver les problèmes) → passe 2 (`VERIFY_PROMPT`, éliminer les fausses alertes ; sautée si la passe 1 répond « Aucun problème », désactivable avec `REVIEW_VERIFY=0`) → publie ou met à jour un commentaire unique sur la PR, retrouvé grâce à `MARKER`. Le diff est tronqué à `MAX_DIFF_CHARS`. Les erreurs passent par `ReviewError` pour donner un message lisible dans les logs Actions.
- Les prompts sont formatés avec `str.format` : le diff est injecté comme valeur, donc les accolades du code ne cassent rien (testé).
- `scripts/eval_review.py` : banc d'essai qui mesure la qualité de la revue sur `tests/fixtures/piege.diff` (3 erreurs cachées : secret en dur, division par zéro, injection de commande — objectif 3/3) et `tests/fixtures/propre.diff` (code correct — objectif 0 fausse alerte). Le score repose sur des mots-clés (`EXPECTED`) et le comptage des lignes 🔴🟠🟡 : le format de sortie du prompt (`- 🔴 critique / 🟠 important / 🟡 mineur — ...`, et `✅ Aucun problème important détecté.`) est donc un contrat entre `ai_review.py`, `eval_review.py` et les tests. Toute modification des prompts doit être évaluée avec ce banc (les messages de commit rapportent les scores).
- Les tests importent ces scripts en ajoutant `scripts/` à `sys.path` (ce n'est pas un package).

### CI/CD (`.github/workflows/`)
- `ci.yml` : lint + tests → build Docker + test `/health` → **déploiement staging** uniquement sur push vers `main`, sur le runner auto-hébergé `[self-hosted, atelier]`, via `docker compose` (projet `atelier-staging`, port 8080, `TAG` = SHA du commit).
- `ai-review.yml` : revue IA avec `qwen3.5:4b` sur le runner auto-hébergé, uniquement pour les PR du dépôt lui-même (jamais de fork, puisque le job s'exécute sur le PC). `continue-on-error: true` : la revue est un avis, elle ne bloque pas la PR. `tests/fixtures/*` est exclu du diff relu (ces fichiers contiennent volontairement du code piégé).
- `docker-compose.yml` utilise `network_mode: host` pour que le conteneur atteigne l'Ollama de Windows ; ne pas passer en mode bridge sans revoir `OLLAMA_URL`.

## Règles de travail

- Ne jamais pousser directement sur `main` : toujours une branche, puis une PR (`main` est protégée, la CI doit être verte).
- Avant de proposer un commit : lancer `ruff check .` et `pytest -v`, et vérifier `git status` (aucun fichier parasite).
- Ne jamais commiter `.env`, des secrets, ni le dossier du runner (`~/actions-runner` est hors du dépôt).
- Toute modification des prompts de `scripts/ai_review.py` doit être mesurée avec `python3 scripts/eval_review.py --runs 3`, et le score noté dans le message de commit.
- Expliquer les changements en français et rester simple : l'utilisateur est en train d'apprendre.
