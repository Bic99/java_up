#!/usr/bin/env bash
# Run the LEGACY JAligner core over one corpus case via the Drive harness.
# Requires ./harness/build_legacy.sh to have been run first.
#
# Usage: run_jaligner.sh <case-dir> <matrix> <gapopen> <gapextend> <outfile>
set -euo pipefail

CASE_DIR="${1:?case dir required}"
MATRIX="${2:-BLOSUM62}"
GAPOPEN="${3:-10.0}"
GAPEXTEND="${4:-0.5}"
OUTFILE="${5:?outfile required}"

OUT="build/legacy-classes"
DRV="build/driver"
[ -d "$OUT" ] || { echo "ERROR: run ./harness/build_legacy.sh first" >&2; exit 127; }

# Same platform detection as build_legacy.sh (Windows needs ';').
if [ -f build/classpath-separator.txt ]; then
  CPSEP=$(cat build/classpath-separator.txt)
else
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*) CPSEP=';' ;;
    *)                    CPSEP=':' ;;
  esac
fi

if java -Xmx2g -cp "$OUT$CPSEP$DRV" Drive \
     "${CASE_DIR}/a.fasta" "${CASE_DIR}/b.fasta" \
     "$MATRIX" "$GAPOPEN" "$GAPEXTEND" > "$OUTFILE" 2>"$OUTFILE.err"; then
  rm -f "$OUTFILE.err"
else
  # A thrown exception IS the captured behaviour for that input, not an error
  # in capture. Record it verbatim so compare.py can see it.
  { echo "LEGACY_FAILED=1"; head -3 "$OUTFILE.err"; } > "$OUTFILE"
  rm -f "$OUTFILE.err"
fi

# The JVM writes CRLF on Windows. The golden master is stored with LF, so
# normalise here or every capture differs byte-for-byte on Windows.
tr -d '\r' < "$OUTFILE" > "$OUTFILE.tmp" && mv "$OUTFILE.tmp" "$OUTFILE"

[ -f build/legacy-commit.txt ] && cp build/legacy-commit.txt "${OUTFILE}.commit"
echo "wrote ${OUTFILE}"
