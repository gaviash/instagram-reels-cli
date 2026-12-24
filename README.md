# instagram-reels-cli

CLI locale, pensée pour les agents IA, qui cherche des Reels Instagram **publics** par mot-clé ou hashtag, lit les tendances et récupère métadonnées et vidéos. Pas de compte, de cookie, de proxy ni de service payant. La recherche réutilise les fonctions Python d'[omkarcloud/instagram-scraper](https://github.com/omkarcloud/instagram-scraper) (licence MIT, commit épinglé dans `UPSTREAM_COMMIT`). Les métadonnées complémentaires et les téléchargements passent par yt-dlp.

```bash
git clone https://github.com/gaviash/instagram-reels-cli.git && cd instagram-reels-cli
./install.sh --online          # ~1 min : upstream épinglé, .venv, 35 tests, diagnostic, 1 vraie recherche
./reels help                   # aide ; ./reels help guide pour le mode d'emploi complet
./reels search "ai tools" --limit 10 --sort plays --enrich ytdlp
```

macOS : mêmes commandes, mais Python ≥ 3.10 requis (celui d'Apple est en 3.9), `brew install uv yt-dlp ffmpeg gh`, et `~/.local/bin` à ajouter au PATH de zsh ([GUIDE § 1](docs/GUIDE.md#1-installation)).

Windows (PowerShell 5.1 ou 7) : `powershell -ExecutionPolicy Bypass -File .\install.ps1 -Online`, puis `.\reels.ps1 help`. Sous Git Bash (le shell de Claude Code), mêmes commandes que Linux. Détails : [GUIDE § 1](docs/GUIDE.md#1-installation).

| Commande | Rôle |
|---|---|
| `search "mot clé"` / `hashtag tag` | Reels + mots-clés associés (vues, auteur, légende, date estimée) |
| `… --enrich ytdlp\|omkar` | + likes, commentaires, date exacte (omkar : + audio, durée, sujets) |
| `trending` | sujets du moment (/explore/) |
| `details <url>` / `meta <url>… \| -` | un Reel via Omkar / via yt-dlp (+ `--comments N`) |
| `audio <id>` | un son et les Reels qui l'utilisent, tous les champs remplis |
| `download <url>` | MP4 H.264 via yt-dlp |
| `doctor [--online]` | diagnostic |

Formats : texte tabulé (défaut), `--json`, `--full`, `--urls`. Codes de sortie : 0 ok, 2 entrée invalide, 3 aucun résultat, 4 introuvable, **5 refusé par Instagram (arrêter)**, 6 erreur passagère, 7 échec yt-dlp, 8 installation incomplète.

| Document | Contenu |
|---|---|
| [AGENTS.md](AGENTS.md) | consignes de mise en place et d'usage pour un agent |
| [docs/GUIDE.md](docs/GUIDE.md) | mode d'emploi complet : champs disponibles, veille, yt-dlp, limites |
| [docs/SECURITY_REPORT.md](docs/SECURITY_REPORT.md) | audit de sécurité de l'upstream et de la CLI |
| [docs/BENCHMARK.md](docs/BENCHMARK.md) | mesures réelles : champs, fraîcheur, temps, tokens |
| [docs/REVIEW_CODEX.md](docs/REVIEW_CODEX.md) | revue Codex : décisions point par point |
| [skill/instagram-reels/SKILL.md](skill/instagram-reels/SKILL.md) | compétence Claude Code (à copier soi-même) |
| [bench/](bench/README.md) | scripts pour refaire les mesures |

- Usage personnel et modéré : les conditions d'utilisation d'Instagram interdisent la collecte automatisée, et les vidéos appartiennent à leurs auteurs.
- Fragilité : les identifiants de requête internes d'Instagram changent sans préavis (code 6). Voir GUIDE § 10 pour mettre à jour.
- Licence : [MIT](LICENSE). La bibliothèque omkarcloud, téléchargée à l'installation, garde sa propre licence MIT.
