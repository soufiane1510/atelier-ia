"""Revue de code d'une pull request par le modèle local (Ollama).

Lancé par la CI sur le runner de l'atelier. Utilise uniquement la bibliothèque standard
de Python : rien à installer sur le runner.

Variables d'environnement :
  GITHUB_TOKEN, GITHUB_REPOSITORY, PR_NUMBER  -> pour poster le commentaire
  DIFF_FILE                                  -> fichier contenant le diff de la PR
  OLLAMA_URL (défaut http://localhost:11434), REVIEW_MODEL (défaut qwen3.5:4b)
  GITHUB_API_URL (défaut https://api.github.com)
"""

import json
import os
import sys
import urllib.request

MARKER = "<!-- revue-ia-atelier -->"  # permet de retrouver et mettre à jour notre commentaire
MAX_DIFF_CHARS = 12_000  # un petit modèle ne peut pas tout lire : on tronque

PROMPT = """Tu es un relecteur de code expérimenté et bienveillant.
Voici le diff d'une pull request. Fais une revue en français, en Markdown, avec 3 sections :

### Bugs potentiels
### Sécurité
### Lisibilité et bonnes pratiques

Règles :
- Sois concret : cite le fichier et la ligne concernés.
- Maximum 3 remarques par section, les plus importantes d'abord.
- Si une section n'a rien d'important, écris simplement « RAS ».
- Ne réécris pas tout le code.

Diff :
```diff
{diff}
```"""


def build_prompt(diff: str) -> tuple[str, bool]:
    """Construit le prompt et indique si le diff a été tronqué."""
    truncated = len(diff) > MAX_DIFF_CHARS
    if truncated:
        diff = diff[:MAX_DIFF_CHARS] + "\n... (diff tronqué)"
    return PROMPT.format(diff=diff), truncated


def http_json(method: str, url: str, data=None, headers=None, timeout=60):
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        return json.loads(raw) if raw else None


def ask_model(prompt: str) -> str:
    url = os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/chat"
    payload = {
        "model": os.getenv("REVIEW_MODEL", "qwen3.5:4b"),
        "messages": [{"role": "user", "content": prompt}],
        "stream": False,
        "think": False,
    }
    return http_json("POST", url, payload, timeout=600)["message"]["content"]


def post_or_update_comment(body: str) -> None:
    api = os.getenv("GITHUB_API_URL", "https://api.github.com")
    repo, pr = os.environ["GITHUB_REPOSITORY"], os.environ["PR_NUMBER"]
    headers = {
        "Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}",
        "Accept": "application/vnd.github+json",
    }
    comments = http_json("GET", f"{api}/repos/{repo}/issues/{pr}/comments?per_page=100", headers=headers)
    existing = next((c for c in comments if MARKER in c.get("body", "")), None)
    if existing:
        http_json("PATCH", existing["url"], {"body": body}, headers)
        print("Commentaire de revue mis à jour.")
    else:
        http_json("POST", f"{api}/repos/{repo}/issues/{pr}/comments", {"body": body}, headers)
        print("Commentaire de revue publié.")


def main() -> int:
    with open(os.environ["DIFF_FILE"], encoding="utf-8", errors="replace") as f:
        diff = f.read()
    if not diff.strip():
        print("Diff vide : rien à relire.")
        return 0

    prompt, truncated = build_prompt(diff)
    review = ask_model(prompt)

    model = os.getenv("REVIEW_MODEL", "qwen3.5:4b")
    footer = f"\n\n---\n*Revue générée par `{model}` en local sur l'atelier. Avis indicatif : à vérifier.*"
    if truncated:
        footer += "\n*Le diff était long : seule la première partie a été relue.*"
    post_or_update_comment(f"{MARKER}\n## 🤖 Revue IA\n\n{review}{footer}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
