#!/usr/bin/env bash
# Deterministic ingestion pipeline for notes-brain, safe to run on a schedule.
#
# Does the no-judgement, no-API part end to end:
#   export new/changed Apple Notes  ->  classify  ->  route  ->  clean handlers
#
# It deliberately does NOT run the flagship distillation (recipe / business_idea
# / thought), which needs an API key and benefits from agent judgement. Run that
# separately: see README.md. The deterministic clean handlers are idempotent
# (they rebuild their archive each run), so re-running is safe.

set -euo pipefail
cd "$(dirname "$0")/../.."          # project root
PY=/usr/bin/python3

echo "[$(date '+%F %T')] notes-brain pipeline start"
"$PY" _config/exporter/export_notes.py
"$PY" 01_classify/classify.py
"$PY" 02_route/route.py
"$PY" 03_handlers/clean_handler.py --all
"$PY" 03_handlers/recipe/cookbook_bridge.py >/dev/null || true

# Commit the run so the corpus stays versioned. Never fails the pipeline.
if [ -n "$(git status --porcelain)" ]; then
  git add -A
  git commit -q -m "auto: pipeline run $(date '+%F %T')" || true
fi
echo "[$(date '+%F %T')] notes-brain pipeline done"
