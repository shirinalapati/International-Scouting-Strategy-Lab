#!/usr/bin/env bash
# Build the application and publish app/dist to the gh-pages branch (GitHub Pages, "deploy from branch").
# Usage: scripts/deploy_pages.sh
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE="https://github.com/shirinalapati/International-Scouting-Strategy-Lab.git"
SHA="$(git -C "$ROOT" rev-parse --short HEAD)"

cd "$ROOT/app"
npm run build
touch dist/.nojekyll   # serve files as-is (no Jekyll processing)

STAGE="$(mktemp -d)"
cp -R dist/. "$STAGE/"
cd "$STAGE"
git init -q
git checkout -q -b gh-pages
git config user.name "$(git -C "$ROOT" config user.name)"
git config user.email "$(git -C "$ROOT" config user.email)"
git config credential.helper ""
git config --add credential.helper "!gh auth git-credential"
git add -A
git commit -q -m "Deploy application build from ${SHA}"
git push -q -f "$REMOTE" gh-pages
echo "Published build ${SHA} to gh-pages"
