#!/usr/bin/env bash
set -euo pipefail

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

: "${HESSEN_AKTUELL_BASE_URL:=https://sandro-abashishvili.de/hessen-aktuell}"
export HESSEN_AKTUELL_BASE_URL

python3 -m shared.py.news_pipeline

if [[ "${SKIP_DIAGNOSTICS:-0}" == "1" ]]; then
  echo "Diagnostics skipped."
else
  python3 -m shared.py.diagnostics
  if [[ "${SKIP_LAYOUT_AUDIT:-0}" != "1" ]] && command -v node >/dev/null 2>&1 && [[ -f "$PROJECT_ROOT/scripts/layout_audit.mjs" ]] && [[ -d "/home/sandro/workspace_tools/code_quality/node_modules/playwright" ]]; then
    node "$PROJECT_ROOT/scripts/layout_audit.mjs"
  fi
fi

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  git status --short
  if [[ "${AUTO_COMMIT:-0}" == "1" ]]; then
    git add -A -- \
      index.html \
      archive \
      cities \
      topics \
      jobs \
      service \
      sitemap.xml \
      robots.txt \
      shared/data/news \
      shared/data/jobs \
      shared/assets/news/items \
      shared/assets/news/topics \
      shared/assets/jobs
    if git diff --cached --quiet; then
      echo "No generated changes to commit."
    else
      git commit -m "Update Hessen Aktuell generated site"
      git push
    fi
  fi
else
  echo "Not a git repository yet; generation and diagnostics completed only."
fi
