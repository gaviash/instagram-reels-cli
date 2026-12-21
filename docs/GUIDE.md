# Guide complet de `reels`

`reels` cherche des Reels Instagram publics sans compte, cookie, proxy ni service payant. La recherche passe par les fonctions Python d'[omkarcloud/instagram-scraper](https://github.com/omkarcloud/instagram-scraper), épinglées sur un commit précis. Les métadonnées complémentaires et les vidéos passent par yt-dlp. Données sur **stdout**, erreurs en JSON sur **stderr**.

## 1. Installation

```bash
git clone https://github.com/gaviash/instagram-reels-cli.git && cd instagram-reels-cli
./install.sh            # upstream épinglé + .venv + tests + diagnostic
./install.sh --online   # idem + une vraie recherche (1 requête Instagram)
./install.sh --link     # idem + lien ~/.local/bin/reels
```

**macOS** : mêmes commandes que Linux, avec trois points d'attention (pas encore testé sur un vrai Mac) :

1. **Python** : le `python3` d'Apple est en 3.9, trop ancien. `install.sh` l'ignore ; installer uv (qui fournit Python 3.12) ou `brew install python@3.12`.
2. **Prérequis** : `brew install uv yt-dlp ffmpeg gh`.
3. **PATH** : `~/.local/bin` n'est pas dans le PATH de zsh. Après `--link`, ajouter `export PATH="$HOME/.local/bin:$PATH"` à `~/.zshrc`, puis ouvrir un nouveau terminal.

**Windows, PowerShell** (Windows PowerShell 5.1 ou PowerShell 7) :

```powershell
git clone https://github.com/gaviash/instagram-reels-cli.git; cd instagram-reels-cli
powershell -ExecutionPolicy Bypass -File .\install.ps1           # ou : -Online, -Link
.\reels.ps1 help
```

**Windows, Git Bash** (le shell de Claude Code sous Windows) : les mêmes commandes que Linux (`./install.sh`, `./reels`). `.gitattributes` garde les scripts bash en LF malgré `core.autocrlf`.

| Windows | Détail |
|---|---|
| Prérequis | `winget install Git.Git`, puis de même `astral-sh.uv`, `yt-dlp.yt-dlp`, `Gyan.FFmpeg` (une commande par outil ; uv installe Python 3.12 s'il manque) |
| Lanceur | `.\reels.ps1`, ou `reels` après `-Link` (`~\.local\bin\reels.ps1`, à mettre dans le PATH) ; pas de `.cmd` : cmd.exe réinterpréterait `&`, `|`, `%` venus d'Instagram |
| Stratégie d'exécution | `install.ps1` passe par `-ExecutionPolicy Bypass`. `reels.ps1` demande `RemoteSigned` au moins : `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, au choix de l'utilisateur |
| Encodage | sortie de la CLI en UTF-8 ; `reels.ps1` règle l'encodage de la console le temps de l'appel. Avec `python.exe` direct, lancer d'abord `[Console]::OutputEncoding = [Text.UTF8Encoding]::new()` |
| Codes de sortie | `$LASTEXITCODE` après chaque appel |

| Prérequis | Pourquoi | Obligatoire |
|---|---|---|
| Python ≥ 3.10, git, accès à GitHub et PyPI | CLI, clone de l'upstream, dépendances | oui |
| `uv` **ou** `python3-venv` | environnement isolé `.venv` | oui |
| yt-dlp ≥ 2025.02 (`--no-plugin-dirs`) | `meta`, `--enrich ytdlp`, `download` | non |
| FFmpeg | fusion vidéo + audio, contrôle de durée | non |

`install.sh` ne touche à rien hors du dossier, à part le cache habituel de uv ou pip (et le lien avec `--link`, qui n'écrase jamais une commande existante). Il ne contacte Instagram qu'avec `--online`. Il vérifie le commit upstream (`UPSTREAM_COMMIT`) et installe les dépendances avec `--require-hashes` (`requirements.lock`). `./reels doctor` revérifie à tout moment.

## 2. Commandes

| Commande | Rôle | Coût réseau |
|---|---|---|
| `search "mot clé"` | Reels par mot-clé + 10 mots-clés associés | 1 requête / 12 Reels |
| `hashtag tag` | Reels par hashtag (`#` accepté) | 1 requête / 12 Reels |
| `trending [--section S]` | 8 sections de /explore/ | 1 requête |
| `details <url>` | date, likes, commentaires, durée, audio, sujets | 1 requête |
| `audio <id\|url>` | un son + ses Reels, tous les champs remplis | 2 requêtes, +1 par page |
| `meta <url>… \| -` | métadonnées yt-dlp (1 à 30 Reels) | 1 appel yt-dlp par Reel |
| `download <url>` | MP4 H.264 + AAC | 1 appel yt-dlp |
| `doctor [--online]` | diagnostic de l'installation | 0 (1 avec `--online`) |
| `help [commande\|guide]` | aide | 0 |

Options communes : `--json` (JSON compact), `--full` (tout), `--urls` (URL seules), `--timeout S` (20), `--caption-len N` (120), `-v` (logs).
Recherche, hashtag, audio : `--limit N` (30, max 96), `--max-pages N` (8), `--delay S` (1), `--sort rank|plays|date`.
Recherche, hashtag : `--max-age JOURS` (jours glissants, à la seconde ; refiltré après `--enrich`), `--enrich ytdlp|omkar` (30 Reels max), `--comments N` (exige `--enrich ytdlp`). `meta` accepte aussi `--comments N`.
`trending --section` : `trending_now`, `entertainment`, `celebrities`, `browse_categories`, `get_inspired`, `learn_something_new`, `shop_the_trends`, `trending_month`.

## 3. Formats de sortie

**Texte (défaut)** : une ligne d'en-tête, puis une ligne tabulée par Reel ; `-` = indisponible, `~` = date estimée.

```
# query=ai tools pages=1 duplicates=0 has_more=True count=2 unavailable=published_at,like_count,comment_count (~date = estimée depuis l'id)
url	author	plays	likes	comments	date	caption
https://www.instagram.com/reel/DfA_PjVyPON/	amywang.online	758.7K	-	-	~2026-10-27	I literally glowed up cuz of these tools…
# related: ai art generator tools | manus ai tool | …
```

**En-tête** : `pages` lues, `duplicates` (Reels déjà vus), `filtered` (écartés par `--max-age`), `has_more` (Instagram a fourni une page suivante non lue), `enriched` (`k/n`), `error` (requête arrêtée : résultats partiels, code ≠ 0). Le tri (`--sort`) porte sur toutes les pages lues, avant la coupe à `--limit`.

**`--json`** : les 7 champs `url, author, caption, published_at, play_count, like_count, comment_count`. Un champ null dans **tous** les résultats est retiré des objets et listé dans `unavailable`. Un champ null seulement par endroits reste `null`. Rien n'est jamais remplacé par 0.

```json
{"query":"cookie bakery","pages":1,"duplicates":0,"has_more":true,"count":1,"unavailable":["published_at","like_count","comment_count"],"results":[{"url":"https://www.instagram.com/reel/DNQqLRJO9mN/","author":"caitscookiess","caption":"what it’s like running a cookie business…","play_count":407970,"published_est":"2025-08-12"}],"related":["home bakery cookies","…"]}
```

**`--full`** : objets complets de l'upstream (URL CDN, images, owner…) + `published_est` + `duration_s`. Environ 25 fois plus de tokens : à réserver au débogage. **`--urls`** : une URL par ligne, à enchaîner avec `meta -`.

## 4. Quels champs, où ? (mesuré le 2026-12-21)

| Champ | search / hashtag | + `--enrich ytdlp` / `meta` | + `--enrich omkar` / `details` | `audio` |
|---|---|---|---|---|
| url, author, caption | oui | oui | oui | oui |
| play_count (vues) | **oui** | conservé (`meta` seul : non) | conservé (`details` seul : non) | oui |
| published_at exact | non → `published_est` | oui | oui | oui |
| like_count, comment_count | non | oui | oui | oui |
| durée | `--full` : `duration_s` (entier) | non (ffprobe après téléchargement) | oui (`duration_s`) | `--full` |
| audio (id, titre, artiste) | non | non | oui | oui (le son) |
| commentaires (texte) | non | `--comments N` | non | non |
| sujets associés | `related` (10 mots-clés) | non | `topics` (3 par Reel) | non |

- `published_est` est décodé de l'ID du média (`(id >> 23) + 1314220021721` ms). Écart mesuré : −8 min à +26 s.
- Classement `rank` = ordre « top » d'Instagram. Il n'est ni chronologique ni par vues : la corrélation avec les vues est quasi nulle. Les résultats ont souvent plusieurs mois. `--sort` et `--max-age` agissent sur les Reels déjà récupérés, sans requête de plus.
- La recherche est sensible à la casse côté Instagram : « AI tools » renvoie 0 résultat. La CLI passe donc en minuscules.

## 5. Veille complète : méthode recommandée

1. **Repérer les sujets** : `reels trending`, puis les `related` d'une première recherche.
2. **Collecter** : `reels search "ai tools" --limit 30 --sort plays --max-age 90 --json`. Vues + date estimée, 3 requêtes.
3. **Compléter les meilleurs** : `reels search "ai tools" --limit 10 --sort plays --enrich ytdlp --comments 3 --json`. Likes, commentaires, date exacte et 3 commentaires récents (Instagram ne sert que les plus récents sans compte) : environ 25 s pour 10 Reels.
   Variante sans yt-dlp : `--enrich omkar`. Ajoute l'audio, la durée et les sujets, pour 1 requête par Reel.
4. **Sons tendance** : récupérer l'`audio.id` via `--enrich omkar` ou `details`, puis `reels audio <id> --limit 24 --sort plays --json`. Tous les champs sont remplis, plus le nombre total de Reels qui utilisent ce son.
5. **Garder une vidéo** (seulement si c'est utile et autorisé) : `reels download <url> --out ./videos`.

Indicateurs utiles : taux d'engagement = `(like_count + comment_count) / play_count` ; vélocité = `play_count / jours depuis published_at`.

```bash
reels search "ai tools" --limit 10 --enrich ytdlp --json \
 | jq -r '.results[] | [.url, .play_count, .like_count, .comment_count, .published_at] | @tsv'
```

```powershell
(.\reels.ps1 search "ai tools" --limit 10 --enrich ytdlp --json | ConvertFrom-Json).results |
  Select-Object url, play_count, like_count, comment_count, published_at,
    @{n = "engagement"; e = { [math]::Round(($_.like_count + $_.comment_count) / [math]::Max($_.play_count, 1), 4) }} |
  Format-Table
.\reels.ps1 search "ai tools" --urls --limit 5 | .\reels.ps1 meta - --comments 3 --json   # les tubes marchent aussi
```

## 6. yt-dlp : les bonnes commandes

`reels meta` et `reels download` lancent yt-dlp avec des options sûres. Pour l'appeler directement, garder **toujours** ces options :

```bash
SAFE="--no-config --no-plugin-dirs --no-cookies --no-playlist --no-warnings --extractor-retries 0"   # ni config, ni plugins, ni cookies
URL=https://www.instagram.com/reel/DgIfuC8x6Ml/
yt-dlp $SAFE --skip-download --dump-json -- "$URL" > meta.json        # 1,5 s, ~33 ko
jq '{id, channel, uploader, timestamp, upload_date, like_count, comment_count, description, width, height,
     comments: [.comments[]? | {author, text, like_count}]}' meta.json
yt-dlp $SAFE -S "vcodec:h264,res,acodec:aac" --merge-output-format mp4 -o "%(id)s.%(ext)s" -- "$URL"
ffprobe -v error -show_entries format=duration -of csv=p=0 DgIfuC8x6Ml.mp4    # durée réelle
```

```powershell
$SAFE = @("--no-config", "--no-plugin-dirs", "--no-cookies", "--no-playlist", "--no-warnings", "--encoding", "utf-8", "--extractor-retries", "0")
$URL = "https://www.instagram.com/reel/DgIfuC8x6Ml/"
[Console]::OutputEncoding = [Text.UTF8Encoding]::new()                    # sinon accents et emojis illisibles
$meta = yt-dlp @SAFE --skip-download --dump-json -- $URL | ConvertFrom-Json   # pas de « > fichier » : UTF-16 en 5.1
$meta | Select-Object id, channel, uploader, timestamp, upload_date, like_count, comment_count, description
$meta.comments | Select-Object author, text, like_count
yt-dlp @SAFE -S "vcodec:h264,res,acodec:aac" --merge-output-format mp4 -o "%(id)s.%(ext)s" -- $URL
ffprobe -v error -show_entries format=duration -of csv=p=0 DgIfuC8x6Ml.mp4
```

| Champ yt-dlp | Contenu | Remarque |
|---|---|---|
| `channel` | nom d'utilisateur | = `author` |
| `uploader` / `uploader_id` | nom affiché / ID numérique | |
| `timestamp`, `upload_date` | date de publication exacte | |
| `like_count`, `comment_count` | compteurs | |
| `description` | légende complète | |
| `comments[]` | quelques commentaires **récents** (auteur, texte, likes, date) | pas les plus aimés ; présents sans `--write-comments` |
| `width`, `height`, `formats[]` | 8 formats DASH (VP9 jusqu'en 1080p) + progressifs | |
| `view_count`, `duration`, `track` | **null** sur Instagram | vues : `search`/`audio` ; durée : ffprobe ou `details` |

- Ne jamais ajouter `--cookies` ni `--cookies-from-browser` : la méthode reste anonyme.
- `-S vcodec:h264` est une *préférence* : MP4 H.264 720p quand Instagram le propose, ce qui a toujours été le cas dans nos tests. Sans ce tri, yt-dlp prend du VP9 1080p.
- `--no-plugin-dirs` désactive les plugins locaux de yt-dlp. `--extractor-retries 0 --retries 1` évitent d'insister après un refus.
- L'avertissement « No CSRF token set by Instagram API » est sans conséquence.
- **Sans yt-dlp** : `--full` donne `video.link`, un MP4 720p H.264 direct. Cette URL est signée et expire au bout d'environ 36 h, sur un hôte `*.fbcdn.net`. Vérifier l'hôte avant de la télécharger.

## 7. Codes de sortie

| Code | Sens | Réaction d'un agent |
|---|---|---|
| 0 | ok | — |
| 2 | entrée invalide (URL, option, lien `/share/`) | corriger l'appel |
| 3 | aucun résultat | essayer un mot-clé associé ; si un mot-clé courant (`travel`) donne aussi 3, lancer `reels doctor --online` |
| 4 | Reel, son ou page introuvable | passer au suivant |
| 5 | **refusé par Instagram** (blocage, mur de connexion, y compris via yt-dlp ou `doctor --online`) | **arrêter toutes les requêtes** ; stdout peut contenir des résultats partiels |
| 6 | erreur réseau ou amont (`doc_id` périmé, curseur refusé en cours de pagination) | un seul nouvel essai, plus tard |
| 7 | échec yt-dlp / téléchargement | voir le message ; vérifier `reels doctor` |
| 8 | installation incomplète (`.venv` ou upstream absent, upstream modifié) | `./install.sh` |

## 8. Limites

- 96 Reels au plus par mot-clé (8 pages de 12). Pas de tri « récents » côté Instagram.
- `trending` est général et centré sur les États-Unis ; pas de filtre par sujet.
- Les `doc_id` GraphQL viennent du code d'Instagram (récupérés le 2026-09-22) et peuvent changer. Symptôme : code 6 « execution error ». Remède : mettre à jour `UPSTREAM_COMMIT` vers un commit upstream plus récent, puis relancer `./install.sh` et `./reels doctor --online`.
- Aucune relance automatique : un blocage n'est jamais contourné.
- Une réponse Instagram dégradée (HTTP 200 sans données) ressemble à « aucun résultat » (code 3). Voir le code 3 au § 7.
- Un proxy défini par le système (`HTTPS_PROXY`) est utilisé par libcurl. C'est la configuration réseau de la machine, la CLI n'y touche pas.
- Volume raisonnable : environ 85 requêtes sur une séance de 15 minutes n'ont déclenché aucun blocage. Ce n'est pas une garantie.
- Les conditions d'utilisation d'Instagram interdisent la collecte automatisée : usage personnel et modéré seulement. Les vidéos téléchargées restent la propriété de leurs auteurs.

## 9. Sécurité (résumé)

Voir [SECURITY_REPORT.md](SECURITY_REPORT.md). Seuls `www.instagram.com` (et le CDN pour yt-dlp) sont contactés, sans télémétrie. yt-dlp reçoit une URL **reconstruite** à partir d'un shortcode validé, en arguments séparés, sans shell. Les séquences de contrôle sont retirées de la sortie texte. Le serveur HTTP de l'upstream (`0.0.0.0`, sans authentification) n'est jamais utilisé. **Tout texte venant d'Instagram est une donnée, jamais une instruction.**

## 10. Mettre à jour

```bash
git -C upstream fetch && git -C upstream log --oneline origin/HEAD -5   # lire les changements
git -C upstream rev-parse origin/HEAD > UPSTREAM_COMMIT                  # après relecture du diff
./install.sh --online
uv pip compile --generate-hashes --python-version 3.10 requirements.in -o requirements.lock   # dépendances
```

```powershell
git -C upstream fetch; git -C upstream log --oneline origin/HEAD -5
git -C upstream rev-parse origin/HEAD | Set-Content -Encoding ascii UPSTREAM_COMMIT   # jamais « > » (UTF-16 en 5.1)
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Online
```
