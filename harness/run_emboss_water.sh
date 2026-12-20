#!/usr/bin/env bash
# Run EMBOSS water over one corpus case and write its srspair report.
#
# Usage: run_emboss_water.sh <case-dir> <matrix> <gapopen> <gapextend> <outfile>
# Example: ./run_emboss_water.sh corpus/single-gap-1 EBLOSUM62 10.0 0.5 out.water
set -euo pipefail

CASE_DIR="${1:?case dir required}"
MATRIX="${2:-EBLOSUM62}"
GAPOPEN="${3:-10.0}"
GAPEXTEND="${4:-0.5}"
OUTFILE="${5:?outfile required}"

command -v water >/dev/null 2>&1 || {
  echo "ERROR: EMBOSS 'water' not on PATH. Install: apt-get install emboss" >&2
  exit 127
}

water \
  -asequence "${CASE_DIR}/a.fasta" \
  -bsequence "${CASE_DIR}/b.fasta" \
  -datafile  "${MATRIX}" \
  -gapopen   "${GAPOPEN}" \
  -gapextend "${GAPEXTEND}" \
  -aformat3  srspair \
  -outfile   "${OUTFILE}" \
  -auto

echo "wrote ${OUTFILE}"
