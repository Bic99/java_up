"""Command line: ``python -m jaligner_py [--json] <a> <b> <matrix> <open> <extend>``.

Ported from ``jaligner.ui.AlignCommandLine.main()``: five positional arguments,
no defaults for the gap penalties, no GUI fallback (ADR 0001). Argument parsing
and printing only; all work is done by the library.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Sequence

from jaligner_py import prepared_matrix
from jaligner_py.core.alignment import align_sequences
from jaligner_py.errors import JAlignerError
from jaligner_py.io.javafloat import parse_float32
from jaligner_py.io.matrices import load_matrix
from jaligner_py.io.report import pair_format, summary
from jaligner_py.io.sequence import read_sequence


def _penalty(text: str) -> float:
    """Parse a gap penalty like ``Float.parseFloat`` (one rounding to float32).

    Ported from ``AlignCommandLine.main()``'s ``Float.parseFloat(args[3])``.
    """
    try:
        return parse_float32(text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(str(exc)) from None


def main(argv: Sequence[str] | None = None) -> int:
    """Run the command line; returns the process exit status.

    Ported from ``AlignCommandLine.main()`` (parse arguments, load matrix,
    align, print). With ``--json`` a ``JAlignerError`` is reported as a single
    JSON object ``{"error": <class name>, "message": <str(exc)>}`` on stdout
    with exit status 1; without it the message goes to stderr.
    """
    parser = argparse.ArgumentParser(
        prog="python -m jaligner_py",
        description="Smith-Waterman-Gotoh local alignment (port of JAligner).",
    )
    parser.add_argument("sequence1", help="file name of sequence #1")
    parser.add_argument("sequence2", help="file name of sequence #2")
    parser.add_argument("matrix", help="bundled scoring matrix id or matrix file path")
    parser.add_argument("open", type=_penalty, help="open gap penalty")
    parser.add_argument("extend", type=_penalty, help="extend gap penalty")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    args = parser.parse_args(argv)

    try:
        s1 = read_sequence(args.sequence1, "A")
        s2 = read_sequence(args.sequence2, "B")
        matrix = load_matrix(args.matrix)
        alignment = align_sequences(
            s1.residues,
            s2.residues,
            prepared_matrix(s1.residues, s2.residues, matrix),
            args.open,
            args.extend,
        )
    except JAlignerError as exc:
        if args.json:
            print(json.dumps({"error": type(exc).__name__, "message": str(exc)}))
        else:
            print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.json:
        print(
            json.dumps(
                {
                    "score": alignment.score,
                    "identity": alignment.identity,
                    "similarity": alignment.similarity,
                    "gaps": alignment.gaps,
                    "length": alignment.length,
                    "aligned_a": alignment.aligned_a,
                    "aligned_b": alignment.aligned_b,
                }
            )
        )
    else:
        print(
            summary(
                alignment,
                name_a=s1.name,
                name_b=s2.name,
                length_a=len(s1.residues),
                length_b=len(s2.residues),
                matrix_name=matrix.name,
                gap_open=args.open,
                gap_extend=args.extend,
            )
        )
        print(pair_format(alignment, s1.name, s2.name))
    return 0
