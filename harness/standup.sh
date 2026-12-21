#!/usr/bin/env bash
# Generate the stand-up and sprint board from the repository itself.
# Replaces the scrum-master agent: on Pro, a prompt is too precious to spend
# on something git already knows. Costs nothing, and the facts are harder to
# fudge than an agent's self-assessment.
#
# Usage: ./harness/standup.sh [since]      e.g. ./harness/standup.sh "1 day ago"
set -uo pipefail

SINCE="${1:-1 day ago}"
OUT="docs/standups/$(date -u +%Y-%m-%d).md"
mkdir -p docs/standups

{
  echo "# Stand-up $(date -u +%Y-%m-%d)"
  echo
  echo "_Generated from git, docs/reviews/ and docs/cross-check-report.md._"
  echo
  echo "## Commits since ${SINCE}"
  echo '```'
  git log --since="${SINCE}" --pretty='%h %ad %s' --date=short 2>/dev/null || echo "(no git history)"
  echo '```'
  echo
  echo "## Reviews"
  if compgen -G "docs/reviews/*.md" >/dev/null; then
    for f in docs/reviews/*.md; do
      v=$(grep -m1 -oE 'APPROVED|CHANGES REQUIRED|REJECTED' "$f" || echo '?')
      printf -- "- %s: **%s**\n" "$(basename "$f")" "$v"
    done
  else
    echo "- none yet"
  fi
  echo
  echo "## Awaiting Product Owner"
  if compgen -G "docs/questions/*.md" >/dev/null; then
    # Matches both '## Q-01 -- title' headings and '- Q-01 ...' list items.
    grep -Hn -E '^(#+ *|- *\**)Q-[0-9]+' docs/questions/*.md 2>/dev/null \
      | sed -E 's|docs/questions/([^:]*):[0-9]+:#* *|- [\1] |' \
      || echo "- (no Q-nn entries found)"
  else
    echo "- none raised yet"
  fi
  echo
  echo "### ADRs still Proposed (blocking implementation)"
  grep -l 'Status:.*Proposed' docs/adr/*.md 2>/dev/null \
    | sed 's|^|- |' || echo "- none"
  echo
  echo "## Evidence"
  if [ -f docs/cross-check-report.md ]; then
    for v in AGREE PORT_DIVERGES IMPLEMENTATIONS_DIVERGE WITNESS_DEFECT_DOCUMENTED DECLARED_DEVIATION INCOMPLETE; do
      printf -- "- %s: %s\n" "$v" "$(grep -c "| $v |" docs/cross-check-report.md)"
    done
  else
    echo "- cross-check not yet run"
  fi
  echo
  echo "## Not done"
  echo "A story is Done only with an approved review AND a passing cross-check row."
  echo "Anything above with a review but no evidence row is **in progress**."
} > "$OUT"

cat "$OUT"
echo
echo "(written to $OUT)"
