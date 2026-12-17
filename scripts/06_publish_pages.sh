#!/usr/bin/env bash
# Publish the latest generated pages to the GitHub Pages site.
# Usage: scripts/06_publish_pages.sh  (after 04 -> 03 -> 05 and/or 11 -> 09)
#
# Works in both layouts:
#   - working project: outputs live under data/out/, site in ./pages-site/
#   - repo checkout:   scripts/ sits beside the published pages at the repo root
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
if [ -d "$ROOT/pages-site/.git" ]; then
  SITE="$ROOT/pages-site"
else
  SITE="$ROOT"          # repo checkout: publish straight to the repo root
fi
OUT="$ROOT/data/out"
SECRET="$ROOT/.api_key"
PAGE_NAME="kvk-409-261212.html"   # dated war link; index.html kept in sync

if [ -f "$SECRET" ] && git -C "$SITE" ls-files --error-unmatch .api_key >/dev/null 2>&1; then
  echo "error: .api_key is tracked in the site repo; refusing to publish" >&2
  exit 1
fi

cp "$OUT/kingdom-war-briefing-standalone.html" "$SITE/index.html"
cp "$OUT/kingdom-war-briefing-standalone.html" "$SITE/$PAGE_NAME"
if [ -f "$OUT/recruits-standalone.html" ]; then
  cp "$OUT/recruits-standalone.html" "$SITE/recruits.html"
fi
cd "$SITE"
git add index.html "$PAGE_NAME"
[ -f "recruits.html" ] && git add recruits.html
if git diff --cached --quiet; then
  echo "no changes to publish"
  exit 0
fi
git -c user.name="macks22" commit -q -m "Refresh briefing $(date +%F)

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>"
git push -q origin main
echo "published: https://macks22.github.io/KenzieBabyLAP/$PAGE_NAME"
echo "(also at the root: https://macks22.github.io/KenzieBabyLAP/ — Pages takes ~30-60s to rebuild)"
