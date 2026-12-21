# Refaire les mesures

Volume limité : environ 40 requêtes au total. Arrêter au premier code 5 ou HTTP 403/429. Les sorties (`raw/`, `out/`) contiennent du contenu de tiers et ne sont pas versionnées.

| Étape | Commande | Requêtes |
|---|---|---|
| Recherche, pages | `../.venv/bin/python -I probe.py search "ai tools" 8` | 8 |
| Hashtag | `../.venv/bin/python -I probe.py hashtag artificialintelligence 2` | 2 |
| Tendances | `../.venv/bin/python -I probe.py trending` | 1 |
| Détails, médias | `../.venv/bin/python -I probe.py details <shortcode>` (idem `media`) | 2 |
| Audio | `../.venv/bin/python -I probe.py audio <audio_id>` | 2 |
| Analyse (hors ligne) | `../.venv/bin/python -I analyze.py search_ai_tools` | 0 |
| Tailles (hors ligne, après 8 pages « ai tools ») | `../.venv/bin/python -I sizes.py` | 0 |
| Tokens (o200k, approximation) | `uvx --with tiktoken python count_tokens.py out` | 0 |
| Temps de bout en bout | `for n in 10 20 50; do time ../reels search "ai tools" --limit $n --json >/dev/null; done` | 8 |

Sous Windows : remplacer `../.venv/bin/python` par `..\.venv\Scripts\python.exe` et mesurer les temps avec `Measure-Command { ..\reels.ps1 search "ai tools" --limit 10 --json }`.

`probe.py` appelle directement les fonctions de l'upstream. Il compte chaque requête HTTP en instrumentant `curl_cffi` et enregistre la réponse brute d'Instagram (`raw/*.http.json`) à côté de la sortie parsée (`raw/*.json`). C'est ce qui permet de distinguer les champs réellement renvoyés de ceux simplement prévus par le parseur.
