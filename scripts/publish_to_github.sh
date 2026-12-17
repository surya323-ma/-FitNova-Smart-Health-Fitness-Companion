#!/usr/bin/env bash
# Usage: ./scripts/publish_to_github.sh https://github.com/<you>/fitnova.git
set -euo pipefail
REMOTE="${1:?Pass your GitHub repo URL, e.g. https://github.com/you/fitnova.git}"
[ -d .git ] || git init -b main
git add .
git commit -m "FitNova: initial commit" || echo "Nothing new to commit"
git remote remove origin 2>/dev/null || true
git remote add origin "$REMOTE"
git push -u origin main
echo "Pushed! Now open https://dashboard.render.com -> New -> Blueprint and pick this repo."
