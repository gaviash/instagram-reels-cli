#!/usr/bin/env bash
# Installation reproductible de `reels`, sans rien modifier hors de ce dossier
# (sauf avec --link : lien symbolique ~/.local/bin/reels). Accès réseau : GitHub (upstream), PyPI
# (dépendances, via le cache habituel de uv ou pip). Aucune requête Instagram sans --online.
#   ./install.sh            installe et vérifie (hors ligne)
#   ./install.sh --online   + une vraie recherche Instagram (1 requête)
#   ./install.sh --link     + rend `reels` disponible dans le PATH
set -euo pipefail
cd "$(cd -P "$(dirname "$0")" && pwd)"

UPSTREAM_URL="https://github.com/omkarcloud/instagram-scraper.git"
COMMIT="$(tr -d '[:space:]' < UPSTREAM_COMMIT)"
[[ "$COMMIT" =~ ^[0-9a-f]{40}$ ]] || { echo "UPSTREAM_COMMIT doit contenir un SHA complet (40 caractères hexadécimaux)" >&2; exit 1; }
ONLINE=""; LINK=""
for arg in "$@"; do
  case "$arg" in
    --online) ONLINE="--online" ;;
    --link) LINK=1 ;;
    *) echo "option inconnue : $arg" >&2; exit 2 ;;
  esac
done
step() { printf '\n== %s\n' "$*"; }
die() { echo "ERREUR : $*" >&2; exit 1; }

step "1/5 Prérequis"
command -v git >/dev/null || die "git est requis"
PY="$(command -v python3.12 || command -v python3 || true)"
[ -n "$PY" ] || die "python3 (>= 3.10) est requis"
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 10))' || die "python >= 3.10 requis ($("$PY" --version))"
echo "python : $("$PY" --version) ($PY)"
command -v yt-dlp >/dev/null && echo "yt-dlp : $(yt-dlp --version)" || echo "yt-dlp : ABSENT (meta, --enrich ytdlp et download indisponibles ; installer : pipx install yt-dlp)"
command -v ffmpeg >/dev/null && echo "ffmpeg : présent" || echo "ffmpeg : ABSENT (yt-dlp ne pourra pas fusionner vidéo + audio ; apt install ffmpeg / brew install ffmpeg)"
command -v ffprobe >/dev/null || echo "ffprobe : ABSENT (durée des vidéos téléchargées non vérifiée)"

step "2/5 Code upstream épinglé ($COMMIT)"
if [ ! -d upstream/.git ]; then
  git clone --quiet "$UPSTREAM_URL" upstream
fi
status="$(git -C upstream status --porcelain)" || die "git status a échoué dans upstream/"
[ -z "$status" ] || die "upstream/ contient des modifications locales : les annuler ou supprimer le dossier"
git -C upstream cat-file -e "$COMMIT^{commit}" 2>/dev/null || git -C upstream fetch --quiet origin
git -C upstream -c advice.detachedHead=false checkout --quiet "$COMMIT"
[ "$(git -C upstream rev-parse HEAD)" = "$COMMIT" ] || die "commit upstream inattendu"
echo "upstream : $(git -C upstream log -1 --format='%h %ad %s' --date=short)"

step "3/5 Environnement virtuel .venv (dépendances vérifiées par hachage)"
if command -v uv >/dev/null; then
  [ -x .venv/bin/python ] || uv venv --quiet --python "$PY" .venv
  uv pip sync --quiet --python .venv/bin/python --require-hashes requirements.lock   # exactement le verrou
elif "$PY" -c 'import ensurepip' 2>/dev/null && { [ ! -x .venv/bin/python ] || .venv/bin/python -m pip --version >/dev/null 2>&1; }; then
  [ -x .venv/bin/python ] || "$PY" -m venv .venv
  .venv/bin/python -m pip install --quiet --require-hashes -r requirements.lock
elif [ -x .venv/bin/python ]; then
  die ".venv existe mais sans pip (créé par uv ?) : le supprimer ou installer uv"
else
  die "ni uv ni python3-venv : installer uv (https://docs.astral.sh/uv/) ou 'sudo apt install python3-venv'"
fi
.venv/bin/python -c 'import curl_cffi; print("curl_cffi :", curl_cffi.__version__)'

step "4/5 Tests hors ligne"
if out="$(.venv/bin/python -I tests/test_reels.py 2>&1)"; then
  echo "$out" | tail -3
else
  echo "$out" >&2; die "tests en échec (détail ci-dessus)"
fi

step "5/5 Diagnostic"
chmod +x reels
set +e; ./reels doctor $ONLINE; code=$?; set -e
case "$code" in
  0) ;;
  5) die "Instagram refuse les requêtes depuis cette IP (code 5) : installation correcte, réessayer plus tard" ;;
  6) die "erreur réseau ou Instagram (code 6) : réessayer plus tard" ;;
  *) die "diagnostic en échec (code $code)" ;;
esac

if [ -n "$LINK" ]; then
  target="$HOME/.local/bin/reels"
  mkdir -p "$HOME/.local/bin"
  if [ -L "$target" ] && [ "$(readlink "$target")" = "$PWD/reels" ]; then
    echo "lien déjà en place : $target"
  elif [ -e "$target" ] || [ -L "$target" ]; then
    die "$target existe déjà et ne pointe pas ici : le retirer soi-même ou garder $PWD/reels"
  else
    ln -s "$PWD/reels" "$target" && echo "lien : $target -> $PWD/reels"
  fi
  case ":$PATH:" in *":$HOME/.local/bin:"*) ;; *) echo "attention : ~/.local/bin n'est pas dans le PATH ; utiliser $target" ;; esac
fi
printf '\nInstallation terminée. Essayer : ./reels help\n'
