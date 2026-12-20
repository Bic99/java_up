#!/usr/bin/env bash
# Sweep every corpus case across the gap-penalty matrix and emit the
# three-way cross-check table to docs/cross-check-report.md.
#
# Usage:  ./harness/crosscheck_sweep.sh   (run from the repo root)
set -uo pipefail

# Windows (Git Bash) usually has 'python', not 'python3'. 'python3' may exist
# only as the Microsoft Store stub, which is on PATH but fails when run -- so
# test that it actually runs rather than only that it exists.
if python3 -c '' >/dev/null 2>&1; then PY=python3; else PY=python; fi

REPORT="docs/cross-check-report.md"
CORPUS="corpus"
# Sweep outputs are scratch. They must never land in corpus/*/expected/, which
# holds the committed golden master and nothing else.
WORK_ROOT="build/crosscheck"
PORT_CMD="${PORT_CMD:-$PY -m jaligner_py --json}"

# Gap penalty grid. Single-gap cases at several extend penalties are what
# expose an affine-gap convention mismatch, so keep more than one extend value.
PARAM_SETS=(
  "BLOSUM62 10.0 0.5"
  "BLOSUM62 10.0 1.0"
  "BLOSUM62 12.0 2.0"
  "BLOSUM50 10.0 0.5"
)

# EMBOSS ships matrices under E-prefixed names.
emboss_matrix() { case "$1" in BLOSUM*|PAM*) echo "E$1";; *) echo "$1";; esac; }

mkdir -p docs
{
  echo "# Cross-check report"
  echo
  echo "Generated: $(date -u +%Y-%m-%dT%H:%M:%SZ)"
  echo
  echo "Three-way score comparison. Agreement between the port and the Java"
  echo "original alone is not acceptance — EMBOSS water is the independent"
  echo "witness. See harness/compare.py for verdict definitions."
  echo
  echo "| case | params | jaligner | jaligner_py | emboss water | verdict |"
  echo "|---|---|---|---|---|---|"
} > "$REPORT"

fail=0
for case_dir in "$CORPUS"/*/; do
  [ -d "$case_dir" ] || continue
  case_id=$(basename "$case_dir")
  for params in "${PARAM_SETS[@]}"; do
    read -r matrix gapopen gapextend <<< "$params"
    tag="${matrix}-${gapopen}-${gapextend}"
    work="${WORK_ROOT}/${case_id}"
    mkdir -p "$work"

    ./harness/run_jaligner.sh "$case_dir" "$matrix" "$gapopen" "$gapextend" \
      "$work/jaligner-$tag.txt" >/dev/null 2>&1 || true

    ./harness/run_emboss_water.sh "$case_dir" "$(emboss_matrix "$matrix")" \
      "$gapopen" "$gapextend" "$work/emboss-$tag.water" >/dev/null 2>&1 || true

    $PORT_CMD "${case_dir}a.fasta" "${case_dir}b.fasta" \
      "$matrix" "$gapopen" "$gapextend" > "$work/port-$tag.json" 2>/dev/null || true

    $PY harness/compare.py \
      --case "$case_id" --params "$matrix/$gapopen/$gapextend" \
      --jaligner "$work/jaligner-$tag.txt" \
      --port     "$work/port-$tag.json" \
      --emboss   "$work/emboss-$tag.water" \
      --case-dir "$case_dir" >> "$REPORT" || fail=1
  done
done

{
  echo
  echo "## Summary"
  echo
  for v in AGREE PORT_DIVERGES IMPLEMENTATIONS_DIVERGE WITNESS_DEFECT_DOCUMENTED INCOMPLETE; do
    printf -- "- %s: %s\n" "$v" "$(grep -c "| $v |" "$REPORT" || true)"
  done
} >> "$REPORT"

echo "wrote $REPORT"
exit $fail
