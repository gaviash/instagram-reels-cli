#!/usr/bin/env bash
# Installation reproductible de `reels`, sans rien modifier hors de ce dossier
# (sauf avec --link : lien symbolique ~/.local/bin/reels).
#   ./install.sh            installe et vérifie (hors ligne)
#   ./install.sh --online   + une vraie recherche Instagram (1 requête)
#   ./install.sh --link     + rend `reels` disponible dans le PATH
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")"

UPSTREAM_URL="https://github.com/omkarcloud/instagram-scraper.git"
COMMIT="$(tr -d '[:space:]' < UPSTREAM_COMMIT)"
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
command -v ffprobe >/dev/null && echo "ffmpeg : présent" || echo "ffmpeg : ABSENT (yt-dlp ne pourra pas fusionner vidéo + audio ; apt install ffmpeg)"

step "2/5 Code upstream épinglé ($COMMIT)"
if [ ! -d upstream/.git ]; then
  git clone --quiet "$UPSTREAM_URL" upstream
fi
if [ -n "$(git -C upstream status --porcelain)" ]; then
  die "upstream/ contient des modifications locales : les annuler ou supprimer le dossier"
fi
git -C upstream cat-file -e "$COMMIT^{commit}" 2>/dev/null || git -C upstream fetch --quiet origin
git -C upstream -c advice.detachedHead=false checkout --quiet "$COMMIT"
[ "$(git -C upstream rev-parse HEAD)" = "$COMMIT" ] || die "commit upstream inattendu"
echo "upstream : $(git -C upstream log -1 --format='%h %ad %s' --date=short)"

step "3/5 Environnement virtuel .venv (dépendances vérifiées par hachage)"
if command -v uv >/dev/null; then
  [ -x .venv/bin/python ] || uv venv --quiet --python "$PY" .venv
  uv pip install --quiet --python .venv/bin/python --require-hashes -r requirements.lock
elif "$PY" -c 'import ensurepip' 2>/dev/null; then
  [ -x .venv/bin/python ] || "$PY" -m venv .venv
  .venv/bin/python -m pip install --quiet --require-hashes -r requirements.lock
else
  die "ni uv ni python3-venv : installer uv (https://docs.astral.sh/uv/) ou 'sudo apt install python3-venv'"
fi
.venv/bin/python -c 'import curl_cffi; print("curl_cffi :", curl_cffi.__version__)'

step "4/5 Tests hors ligne"
.venv/bin/python -I tests/test_reels.py 2>&1 | tail -3

step "5/5 Diagnostic"
chmod +x reels
./reels doctor $ONLINE

if [ -n "$LINK" ]; then
  mkdir -p "$HOME/.local/bin"
  ln -sf "$PWD/reels" "$HOME/.local/bin/reels"
  echo "lien : $HOME/.local/bin/reels -> $PWD/reels"
fi
printf '\nInstallation terminée. Essayer : ./reels help\n'
