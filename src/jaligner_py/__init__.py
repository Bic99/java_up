"""JAligner Python port: Smith-Waterman local alignment with Gotoh affine gaps.

Public API (ADR 0001): ``align``, ``align_files``, ``Alignment``.
"""

from __future__ import annotations

from pathlib import Path

from jaligner_py.core.alignment import Alignment, align_sequences
from jaligner_py.core.scoring import ScoringMatrix
from jaligner_py.io.matrices import load_matrix
from jaligner_py.io.sequence import prepare, read_sequence

__all__ = ["Alignment", "align", "align_files"]


def _resolve(matrix: str | ScoringMatrix) -> ScoringMatrix:
    return load_matrix(matrix) if isinstance(matrix, str) else matrix


def align(
    seq_a: str,
    seq_b: str,
    *,
    matrix: str | ScoringMatrix,
    gap_open: float,
    gap_extend: float,
) -> Alignment:
    """Align two sequence strings. Pure: touches no file except a named matrix.

    Ported from ``SmithWatermanGotoh.align()``. Input is normalised like the
    original's ``SequenceParser.prepare()``: trimmed, upper-cased, whitespace
    removed. ``matrix`` is a bundled matrix name, a matrix file path, or an
    already loaded ``ScoringMatrix``. There are no default penalties, as in the
    original's command line.
    """
    return align_sequences(prepare(seq_a), prepare(seq_b), _resolve(matrix), gap_open, gap_extend)


def align_files(
    path_a: str | Path,
    path_b: str | Path,
    *,
    matrix: str | ScoringMatrix,
    gap_open: float,
    gap_extend: float,
) -> Alignment:
    """Parse two FASTA/plain sequence files and align them.

    Ported from ``AlignCommandLine.main()`` (parse, load matrix, align).
    """
    a = read_sequence(path_a, "A")
    b = read_sequence(path_b, "B")
    return align_sequences(a.residues, b.residues, _resolve(matrix), gap_open, gap_extend)
