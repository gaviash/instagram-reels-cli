# Rapport de sécurité — omkarcloud/instagram-scraper + CLI `reels`

Audit du 2026-12-21 sur le commit `29c1b9c`. Méthode : lecture complète des fichiers demandés, recherche de motifs (`subprocess`, `eval`, `open`, sockets, hôtes, cookies, secrets), journal de chaque requête réelle (méthode, URL, code HTTP), pip-audit et OSV.

## Verdict

Je n'ai trouvé ni code malveillant, ni télémétrie, ni exfiltration. Le code n'exécute aucune commande. **Risque principal : le serveur HTTP** (`0.0.0.0`, sans authentification). Il n'a pas été lancé. **Risque secondaire : juridique et de conformité** (usurpation d'empreinte navigateur, conditions d'utilisation d'Instagram).

| Point | Constat | Gravité |
|---|---|---|
| Destinations réseau | Seulement `www.instagram.com` et `i.instagram.com` (API mobile, utilisée par les fonctions profil, pas par la CLI). Hôtes codés en dur dans `instagram/fetch.py:91-93`. Les 34 requêtes journalisées par la sonde (et celles de la CLI, en `-v`) ne sont allées que vers `www.instagram.com`. | OK |
| Tiers / télémétrie | Aucun. Pas d'analytics ni d'appel vers omkar.cloud. RapidAPI n'apparaît que dans des commentaires. | OK |
| Secrets / cookies | Aucun secret dans le dépôt. Aucune lecture des cookies du navigateur. `csrftoken` et `lsd` sont des valeurs **aléatoires générées localement** (`fetch.py:173-201`) : ni identifiants ni cookies personnels. | OK |
| Exécution de commandes | Aucun `subprocess`, `eval`, `exec` ou `pickle` dans l'upstream. | OK |
| Système de fichiers | Écriture seulement dans `output/` (`main.py`, non utilisé) et dans `$INSTAGRAM_DEBUG_DIR` si cette variable est définie (`fetch.py:239-248`, désactivé par défaut). | Faible |
| SSRF / redirections | Les URL sont construites à partir d'hôtes fixes et d'ID validés (`refs.py` : regex sur username, shortcode, tag, ID numériques). Mots-clés et tags passent en variables GraphQL, jamais dans un chemin d'URL. `get_page` suit les redirections (`fetch.py:537`), mais seulement depuis `www.instagram.com`. curl_cffi 0.17.1 corrige la CVE-2026-33752 (SSRF par redirection, corrigée en 0.15.0). | Faible |
| Timeouts / erreurs | Timeouts de 30 s (GraphQL et mobile) et 45 s (pages). Taxonomie d'erreurs claire (`fetch.py:120-161`). Défaut : les messages d'exception remontent tels quels dans les réponses HTTP 500 (`routes.py:71`). | Faible |
| Serveur `run.py` | `wsgi.Server(("0.0.0.0", PORT))`, 16 threads, sans authentification ni limite de débit (`run.py:19`). Tout appareil du réseau pourrait lancer du scraping avec votre IP. `docker-compose.yaml` publie aussi le port 8000 sur toutes les interfaces. | **Élevé si lancé** — non lancé |
| Contournement | En cas de 403/429, `_retrying` recrée une session avec de nouveaux jetons et relance (`fetch.py:230-266`). C'est un léger contournement des limites. | Moyen → **neutralisé dans la CLI** |
| Usurpation d'empreinte | Empreinte TLS Chrome (`impersonate="chrome"`, `fetch.py:94`), user-agent de l'app Android (`fetch.py:100`). `PolarisSEOIsCrawler: True` se déclare robot d'indexation pour obtenir des compteurs (`queries.py:41`, seulement pour la grille de profil, pas pour la recherche). | Conformité |
| Dépendances | Upstream **non épinglé** (`requirements.txt` : `bottle`, `cheroot`, `curl_cffi` sans version) ; le Dockerfile installerait n'importe quelle version. Installé ici : curl-cffi 0.17.1, bottle 0.13.5, cheroot 11.1.2 (+ certifi, cffi, pycparser, jaraco-functools, more-itertools). pip-audit : **0 vulnérabilité connue**. OSV : aucune alerte ouverte sur ces versions (les CVE bottle sont corrigées depuis 0.12.20, la libcurl de curl_cffi depuis 0.7.0b6). | OK (épinglé dans `requirements.lock`) |
| `schemas.py` | Importe `marshmallow` et `schema_fields`, absents du dépôt. Code mort hors du service d'origine ; jamais importé par routes, main ou la CLI. | Info |

## Mesures prises dans la CLI `reels`

1. Import direct des fonctions Python : aucun serveur, aucun port ouvert.
2. `INSTAGRAM_PROXY` est retiré de l'environnement au démarrage. `config.MAX_RETRIES = 1` : aucune relance, donc aucun changement d'identité après un blocage. Un refus donne le code 5 avec la consigne d'arrêter.
3. `download`, `meta` et `--enrich ytdlp` : l'URL est **reconstruite** à partir d'un shortcode validé (`[A-Za-z0-9_-]{5,20}`). La chaîne fournie n'est jamais transmise. yt-dlp reçoit une liste d'arguments sans shell, avec `--` avant l'URL. `--no-config` ignore toute configuration utilisateur qui pourrait contenir `--cookies-from-browser` ou `--exec`. Il reçoit aussi `--no-cookies`, `--no-playlist`, `--restrict-filenames` et un timeout global. `meta` valide toutes les URL avant la première requête.
4. Liens `/share/` refusés : ils exigeraient de suivre une redirection.
5. Les caractères de contrôle (séquences ANSI) des descriptions Instagram sont retirés en sortie texte ; le JSON les échappe.
6. Timeouts explicites (`--timeout`, 20 s par défaut), pause entre pages (1 s), plafond de 8 pages.
7. Pas de téléchargement pendant une recherche. Aucune écriture disque hors de `--out`.
8. `details` et `--enrich omkar` appellent directement la requête anonyme (`PolarisLoggedOutDesktopWWWPostRootContentQuery`). Ils n'essaient plus d'abord la requête « connectée » `/graphql/query`, qui répondait 401 et a répondu **403** après environ 100 requêtes le 2026-12-21 : une requête de moins par Reel, et aucun appel à un endpoint qui refuse.
9. `--enrich` est plafonné à 30 Reels par commande. Au premier refus (code 5), il s'arrête et renvoie les données partielles.
10. yt-dlp : `--no-plugin-dirs` (pas de plugins locaux), `--extractor-retries 0 --retries 1`, erreurs classées sur le message complet. `INSTAGRAM_DEBUG_DIR` et `PORT` sont retirés de l'environnement, comme `INSTAGRAM_PROXY`. Les valeurs venant d'Instagram sont ramenées à une ligne en sortie texte.
11. Windows : lanceur `reels.ps1`, sans `.cmd`. cmd.exe réinterprète `&`, `|`, `%` et `"` dans les arguments d'un fichier batch, et un mot-clé associé venu d'Instagram, relancé par un agent, pourrait y injecter une commande. `install.ps1` ne change pas la stratégie d'exécution : il l'indique et laisse le choix à l'utilisateur.
12. Dépôt : seules `curl_cffi` et ses 3 dépendances sont installées (`bottle` et `cheroot` ne servent qu'au serveur). Elles sont épinglées **avec hachages** (`--require-hashes`). Le commit upstream est vérifié par `install.sh` et `reels doctor`.

## Risques résiduels

Les décisions point par point sur la revue Codex sont dans [REVIEW_CODEX.md](REVIEW_CODEX.md).

- **Proxy système** : libcurl suit `HTTPS_PROXY` s'il est défini (choix réseau de la machine, laissé tel quel).
- **Redirections** : le transport de l'upstream suit les redirections. Le départ se fait toujours sur un hôte Instagram fixe ; une redirection vers un autre hôte reste théorique et non bloquée.
- **`--out`** : choisi par l'appelant ; un lien symbolique placé dans ce dossier n'est pas contrôlé.

- **Contenu non fiable** : descriptions, mots-clés et noms d'auteur sont rédigés par des tiers. On y voit beaucoup d'appels du type « Comment GUIDE… ». Un agent doit les traiter comme des données (consigne dans `SKILL.md`).
- **URL CDN** dans `--full` : signées, elles expirent (~36 h) et pointent vers `*.fbcdn.net`. Un agent qui les télécharge directement doit vérifier l'hôte.
- **Conformité** : les conditions d'utilisation d'Instagram interdisent la collecte automatisée sans autorisation. Usage personnel et modéré seulement ; republier des vidéos de tiers pose une question de droit d'auteur.
- **Fragilité** : les `doc_id` ont été récupérés dans le code d'Instagram le 2026-09-22. Ils peuvent changer sans préavis : la CLI renverra alors le code 6, sans données fausses.
