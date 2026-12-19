#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
python3 scripts/publication-title-gate.py
python3 scripts/editorial-figure-gate.py
python3 scripts/meta-ownership-gate.py
git diff --check
if [ -n "${PUBLISH_LEDGER_SCOPE:-}" ]; then
  python3 scripts/scoped-publication-ledger.py "$PUBLISH_LEDGER_SCOPE"
  git diff --exit-code HEAD -- assets/data/publication-manifest.json journal-monday/assets/data/publication-manifest.json
  git push "$@"
  exit 0
fi
python3 scripts/sync-publication-manifest.py
if [ -d journal-monday ]; then
  manifest=journal-monday/assets/data/publication-manifest.json
else
  manifest=assets/data/publication-manifest.json
fi
git add "$manifest"
if ! git diff --cached --quiet -- "$manifest"; then
  git commit --only "$manifest" -m 'Synchronize publication manifest before deployment'
fi
git push "$@"
