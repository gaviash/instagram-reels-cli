# Revue Codex du 2026-12-21 : décisions

Revue de `gpt-6.2-sol` (effort high) sur le commit `b1add95`, en lecture seule et sans requête Instagram : 26 points et une remarque sur les redirections. Règle de tri : **essentiel ou niche rapide → oui ; niche coûteuse → non ; coûteux → seulement si essentiel ; aucune régression**. Chaque point retenu a son test dans `tests/test_reels.py` (classe `ReviewFixes` et tests mis à jour).

| # | Point | Décision | Raison / mise en œuvre |
|---|---|---|---|
| 1 | `doctor --online` relance après blocage, rend 8 | **oui** | Essentiel, rapide. Transport configuré avant tout appel (`MAX_RETRIES=1`) ; refus en ligne → 5, erreur → 6 ; `install.sh` explique ces codes |
| 2 | `audio` avale un refus sur la page de métadonnées | **oui** | Essentiel. Appels en série avec pause, refus propagé, autres erreurs = métadonnées vides avec avertissement |
| 3 | classement des erreurs yt-dlp sur un texte tronqué | **oui** | Essentiel. Regex sur le texte complet (401/403/429, rate limit, login) ; relances yt-dlp bornées (`--extractor-retries 0 --retries 1`) |
| 4 | tri appliqué après la coupe à `--limit` | **oui** | Rapide. Les pages lues sont gardées entières, triées, puis coupées ; l'enrichissement porte sur les meilleurs |
| 5 | filtre d'âge au jour près, avant les dates exactes | **oui** | Rapide. Comparaison à la seconde (jours glissants) ; nouveau filtrage après `--enrich` |
| 6 | une erreur en page 2 efface la page 1 | **oui** | Valeur nette. Résultats partiels sur stdout + `error` dans l'en-tête + code 5 ou 6 ; « invalid cursor » sur une page suivante → 6 |
| 7 | codes incohérents de `meta` et `--enrich` | **oui** | Rapide. yt-dlp vérifié avant la 1ʳᵉ requête ; réussites émises avant le code 5 |
| 8 | champs `--enrich omkar` invisibles en compact | **oui** | Rapide. `duration_s`, `audio`, `topics` ajoutés aux lignes enrichies ; durée prise d'abord dans les détails |
| 9a | `INSTAGRAM_DEBUG_DIR` hérité écrit sur disque | **oui** | Rapide. Variable retirée au démarrage (avec `INSTAGRAM_PROXY` et `PORT`) |
| 9b | `HTTPS_PROXY` d'environnement suivi par libcurl | non | C'est la configuration réseau de la machine (proxy d'entreprise), pas un proxy payant ; le forcer casserait ces réseaux. Documenté |
| 10 | valeurs multilignes cassent le texte tabulé | **oui** | Rapide. `cell()` met chaque valeur externe sur une ligne |
| 11 | `download` : liens symboliques dans `--out` | non | Niche coûteuse : `--out` est choisi par l'appelant ; yt-dlp gère ses fichiers. Documenté |
| 12 | plugins yt-dlp actifs malgré `--no-config` | **oui** | Rapide. `--no-plugin-dirs` ; `doctor` vérifie que yt-dlp le prend en charge |
| 13 | `readlink -f` non portable | **oui** | Rapide. Résolution des liens en bash pur dans `reels` et `install.sh` |
| 14a | lanceur sans `.venv` : trace shell | **oui** | Rapide. Message JSON + code 8 |
| 14b | choix fin de l'interpréteur, venv d'un autre Python | partiel | Venv créé par uv sans pip détecté avec un message clair ; le reste est une niche coûteuse |
| 15 | test de `doctor` figé sur l'ancien `doc_id`, échec masqué par `tail` | **oui** | Rapide. Test aligné sur le commit chargé ; sortie complète des tests en cas d'échec |
| 16 | intégrité : HEAD seul, venv non synchronisé, SHA mal formé | **oui** | Rapide. `doctor` signale un upstream modifié ; `uv pip sync` (exactement le verrou) ; SHA de 40 caractères exigé ; échec de `git status` détecté |
| 17 | `--link` écrase une commande existante | **oui** | Rapide. Refus si la cible existe et pointe ailleurs ; avertissement si `~/.local/bin` est absent du PATH |
| 18 | compteurs de doublons et rejets confondus, curseur répété | **oui** | Rapide. `duplicates` et `filtered` séparés ; arrêt sur curseur déjà vu ; sens de `has_more` documenté |
| 19 | tri : 0 vue confondu avec inconnu | **oui** | Rapide. Inconnu placé après 0 |
| 20 | validations tardives (`nan`, âge négatif, limite 97, stdin illimité) | **oui** | Rapide. Contrôle avant toute requête ; stdin lu jusqu'à 31 lignes au plus |
| 21a | `HTTPS://` refusé | **oui** | Rapide. Schéma normalisé |
| 21b | shortcode venu d'Instagram non revalidé avant yt-dlp | **oui** | Rapide. `canonical()` valide toujours |
| 21c | chemin ambigu (`/x/reel/<code>`) accepté | non | Sans effet : l'URL est reconstruite à partir du shortcode seul |
| 22 | réponse amont dégradée vue comme « aucun résultat » | non | Coûteux (analyse fine des réponses de l'upstream). Documenté : un code 3 persistant sur un mot-clé courant = vérifier `doctor --online` |
| 23 | `--comments` trié par likes, sans limite en `--full`, sans effet avec omkar | **oui** | Rapide. Ordre d'Instagram conservé, limite appliquée partout, `--comments` exige `--enrich ytdlp` |
| 24 | conteneur et codecs non garantis, ffprobe non borné | **oui** (partiel) | ffprobe borné (le chemin est livré même sans durée) ; ffmpeg et ffprobe vérifiés séparément ; H.264 documenté comme *préférence* |
| 25 | `PORT` non numérique fait planter, sonde yt-dlp non bornée | **oui** | Rapide. `PORT` retiré ; sonde bornée à 15 s |
| 26 | « hors ligne » vs « sans Instagram », critères de `doctor` | **oui** | Doc : accès GitHub et PyPI nécessaires, `warn` toléré pour yt-dlp et ffprobe |
| — | redirections inter-hôtes possibles dans le transport amont | non | Coûteux (modifier le transport de l'upstream) pour un risque théorique : départ toujours sur un hôte Instagram fixe. Documenté |
