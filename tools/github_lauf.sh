#!/usr/bin/env bash
# Startet einen GitHub-Workflow sofort (statt auf den unzuverlässigen Zeitplan zu warten)
# und wartet, bis er fertig ist.   tools/github_lauf.sh nachrichtenlage.yml | drucken.yml
set -u
WF="$1"; REPO="verabing/zeitung"
start=$(date -u +%Y-%m-%dT%H:%M:%SZ)
gh api -X POST "repos/$REPO/actions/workflows/$WF/dispatches" -f ref=main || { echo "Start von $WF fehlgeschlagen"; exit 1; }
for i in $(seq 1 60); do
  sleep 10
  zeile=$(gh api "repos/$REPO/actions/workflows/$WF/runs?per_page=1&event=workflow_dispatch" \
    --jq '.workflow_runs[0] | "\(.created_at) \(.status) \(.conclusion)"' 2>/dev/null)
  set -- $zeile
  if [[ "${1:-}" > "$start" || "${1:-}" == "$start" ]] && [[ "${2:-}" == completed ]]; then
    echo "$WF: ${3:-?}"; [[ "${3:-}" == success ]]; exit $?
  fi
done
echo "$WF: Zeitüberschreitung"; exit 1
