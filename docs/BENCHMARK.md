# Benchmark et tests réels — 2026-12-21

**Conditions** : portable Intel i5-1145G7 (15 Go), Ubuntu 24.04, connexion résidentielle européenne sans proxy, sans compte ni cookie. Requêtes séquentielles entre 15 h 58 et 16 h 12 (heure du PC). Environ 85 requêtes Instagram pour ces mesures (voir § 8 pour la suite). Les données brutes (`bench/raw/`, `bench/out/`) ne sont pas versionnées : elles contiennent du contenu de tiers ; `bench/README.md` explique comment les régénérer.

## 1. Point d'accès vérifié

`queries.py` contient toujours `PolarisLoggedOutPopularSearchPageQuery` → `doc_id 29032174876406682`, envoyé en POST à `https://www.instagram.com/api/graphql`. La même requête sert les mots-clés et les hashtags.

## 2. Tests fonctionnels (fonctions upstream appelées directement)

| Test | Temps/page | Requêtes | Résultats | Uniques | Erreurs / remarques |
|---|---|---|---|---|---|
| search `AI productivity` (casse d'origine) | 0,32 s | 1 | **0** | 0 | HTTP 200 avec des listes vides : la recherche est **sensible à la casse** |
| search `ai productivity`, 3 pages | 0,47–0,64 s | 3 | 36 | 36 | — |
| search `ai tools`, 8 pages | 1,2–1,8 s | 8 | 96 | 96 | `has_more=false` après la page 8 : **plafond de 96** |
| search `software engineering`, 3 pages | 0,57–0,62 s | 3 | 36 | 36 | — |
| search `viral marketing`, 3 pages | 0,49–0,67 s | 3 | 36 | 36 | — |
| search `cookie bakery`, 3 pages | 0,45–0,52 s | 3 | 36 | 36 | — |
| hashtag `#ArtificialIntelligence`, 2 pages | 0,55–0,79 s | 2 | 24 | 24 | seulement 2 mots-clés associés |
| trending (/explore/) | 6,03 s | 1 | 8 sections × 12 | — | mots-clés grand public et centrés sur les États-Unis, sans filtre par sujet |
| details `DfA_PjVyPON`, `DgFmjLkg6wI` | 0,67–0,69 s | 2 | 1 | — | 1ʳᵉ requête **401 « Please wait »** (`/graphql/query` exige une connexion), puis repli réussi sur `/api/graphql` |
| media `DfA_PjVyPON` | 0,63 s | 2 | 3 vidéos, 13 images | — | même 401 puis repli |
| audio `28843478375322172` | 1,67 s | 2 | 12 | 12 | page HTML de 727 ko + `clips/music` de 536 ko |

Mots-clés `ai productivity` et `ai-productivity` : mêmes 12 premiers résultats. Aucun 429, aucun blocage, aucun checkpoint sur la séance. Seul refus : le 401 prévu du `PolarisPostRootQuery`, systématique.

## 3. Métadonnées réellement renvoyées par Instagram

Comptage sur les réponses brutes, pas sur les champs prévus par le parseur. Recherche : 288 éléments ; details : 2 ; audio : 12.

| Champ | search / hashtag | details | audio | yt-dlp |
|---|---|---|---|---|
| URL, ID (pk + shortcode) | 288/288 | oui | 12/12 | oui (shortcode) |
| Créateur | 288/288 | oui | 12/12 | oui |
| Date de publication | **0/288** (estimable depuis l'ID, voir § 4) | oui | 12/12 | oui (`timestamp`) |
| Description | 288/288 | oui | 12/12 | oui |
| Vues (`play_count`) | 288/288 | **null** | 12/12 | null |
| Likes | **0/288** | oui | 12/12 | oui |
| Commentaires | **0/288** | oui | 12/12 | oui |
| Durée | parseur : 0 ; URL CDN `efg.duration_s` : 288/288 (entier) | manifeste DASH (ex. 99,473 s) | 12/12 | null |
| Audio (id, titre, artiste) | **0/288** | oui | 12/12 | null |
| URL vidéo | 288/288 (MP4 720p H.264 progressif, signé, expire ~36 h) | 3 rendus | 12/12 | 8 formats DASH |
| Mots-clés associés | 10 par mot-clé, 2 pour le hashtag, + résumé généré par IA avec sources | 3 sujets par Reel (`related_topic_pills`) | — | — |

**Même Reel (`DgIfuC8x6Ml`) vu par Omkar (route audio) et par yt-dlp** : date `2026-11-24T17:33:26Z` identique, likes 3 = 3, commentaires 6 = 6, description identique. Omkar donne en plus les vues (3 387), la durée (31,972 s ; ffprobe : 31,975 s) et l'audio.

## 4. Fraîcheur et classement

La date estimée depuis l'ID (`(id >> 23) + 1314220021721` ms) a été comparée à `taken_at` sur 13 Reels : écart de −8 min à +26 s.

| Requête | n | Âge médian | < 30 j | < 90 j | Vues médianes | ρ(position, vues) |
|---|---|---|---|---|---|---|
| ai productivity | 36 | 208 j | 1 | 7 | 240 294 | +0,08 |
| ai tools | 96 | 121 j | 7 | 30 | 608 984 | +0,18 |
| software engineering | 36 | 108 j | 2 | 14 | 470 728 | +0,08 |
| viral marketing | 36 | 232 j | 0 | 5 | 1 095 378 | +0,14 |
| cookie bakery | 36 | 173 j | 1 | 9 | 132 594 | +0,12 |
| #artificialintelligence | 24 | 274 j | 0 | 6 | 1 860 095 | +0,23 |

Le classement est celui de la page « top » d'Instagram (pertinence et popularité sur la durée). Il n'est ni chronologique ni trié par vues : la corrélation de Spearman entre position et vues est quasi nulle. Les résultats ont plusieurs mois. Pour les tendances récentes, utiliser `--max-age` et `--sort plays`.

## 5. Téléchargement

| Méthode | Temps | Résultat |
|---|---|---|
| `yt-dlp --dump-json` (sans cookies) | 1,55 s | métadonnées OK, avertissement « No CSRF token » sans conséquence |
| yt-dlp `bv*+ba` | 2,71 s | VP9 1080×1920 + AAC, 31,98 s, 4,96 Mo, décodage complet sans erreur |
| `reels download` (préférence H.264) | ~3 s | H.264 720×1280 + AAC, 40,0 s, 8,2 Mo |
| URL vidéo d'Omkar, sans yt-dlp (`curl`) | 0,59 s | HTTP 200, MP4 H.264 720p + AAC, 99,6 s, 22,5 Mo |

## 6. Taille des sorties — mêmes 8 pages `ai tools`

Tokens comptés avec **tiktoken `o200k_base`**. C'est une approximation : ce n'est pas le tokenizer de Claude, donc les ratios sont plus fiables que les valeurs absolues. « Omkar API » = JSON parsé par l'upstream, servi par pages de 12 (une page entière pour 10 résultats).

| Sortie | 10 rés. octets / tokens | 20 rés. | 50 rés. | 96 rés. |
|---|---|---|---|---|
| Instagram brut | 74 873 / 42 557 | 149 096 / 84 948 | 378 486 / 213 897 | 602 735 / 341 875 |
| Omkar API | 47 800 / 23 279 | 95 077 / 46 467 | 243 413 / 117 452 | 386 554 / 187 467 |
| `reels --full` | 39 547 / 18 983 | 76 755 / 37 351 | 198 836 / 94 955 | 372 738 / 180 473 |
| `reels` (texte) | 2 127 / **713** | 3 935 / 1 365 | 9 716 / 3 365 | 18 373 / 6 438 |
| `reels --json` | 2 695 / **773** | 5 114 / 1 493 | 12 695 / 3 690 | 24 109 / 7 064 |
| `reels --urls` | 440 / 159 | 880 / 318 | 2 200 / 795 | 4 224 / 1 529 |

Réduction mesurée (tokens o200k) de l'API Omkar à la sortie compacte : **÷ 33 en texte, ÷ 30 en `--json`** à 10 résultats ; ÷ 35 et ÷ 32 à 50 résultats. Les descriptions sont tronquées à 120 caractères. Les URL CDN, miniatures et objets imbriqués sont exclus.

## 7. Temps de bout en bout de la CLI (réel, `search "ai tools" --json`, 3 essais chacun)

Pause par défaut de 1 s entre pages, incluse dans les temps.

| Résultats | Pages | Moyenne | Médiane | Min–max | Réussite | Doublons |
|---|---|---|---|---|---|---|
| 10 | 1 | 1,52 s | 1,54 s | 1,22–1,81 s | 3/3 | 0 |
| 20 | 2 | 3,56 s | 3,53 s | 3,33–3,80 s | 3/3 | 0 |
| 50 | 5 | 10,47 s | 10,13 s | 9,71–11,58 s | 3/3 | 0 |

Démarrage de la CLI (`--help`) : 0,05 s. Temps réseau d'une page GraphQL (29 mesures) : moyenne 0,98 s, médiane 0,62 s, max 6,03 s (trending).

**Taux observés** : réussite de toutes les requêtes utiles (hors 401 attendu) ; 0 doublon à l'intérieur d'une même recherche (264 Reels sur 6 requêtes). Les recherches voisines se recoupent : 13 doublons entre requêtes (251 Reels uniques sur 264). La CLI ne déduplique qu'à l'intérieur d'une commande.

## 8. Enrichissement et incident 403 (fin de séance)

| Test | Résultat |
|---|---|
| `search "AI Tools" --limit 5 --sort plays --enrich ytdlp --comments 2` | 13,2 s, 5/5 enrichis, `unavailable` vide : les 7 champs sont remplis |
| `search … --urls \| meta - --json` (2 Reels) | date exacte, likes, commentaires ; `play_count` listé dans `unavailable` |
| `search "cookie bakery" --limit 2 --enrich omkar` (ancienne version, via `posts.full_item`) | 1/2, puis **HTTP 403 sur `PolarisPostRootQuery`** (`/graphql/query`) → arrêt, code 5, résultats partiels conservés |

Après environ 100 requêtes en 25 minutes, l'endpoint « connecté » `/graphql/query` est passé de 401 à 403. La recherche (`/api/graphql`) répondait encore juste avant. La CLI n'appelle plus cet endpoint (`details` et `--enrich omkar` vont directement à la requête anonyme). Les requêtes ont été suspendues une dizaine de minutes avant la vérification finale.

**Vérification finale, après 15 min de pause et la revue Codex.** `doctor --online` (12 Reels en 1,34 s), `search --sort plays`, `details` (1 seule requête), `--enrich omkar` (2/2, plus aucun 403), `audio`, `meta -` avec commentaires, `download` (H.264 720p + AAC, durée vérifiée). Tous en code 0, environ 9 requêtes Instagram et 2 appels yt-dlp.
