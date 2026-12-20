"""JAligner Python port: Smith-Waterman local alignment with Gotoh affine gaps.

Public API (ADR 0001): ``align``, ``align_files``, ``Alignment``.
"""

from __future__ import annotations

from pathlib import Path

from jaligner_py.core.alignment import MAX_SEQUENCE_LENGTH, Alignment, align_sequences
from jaligner_py.core.scoring import ScoringMatrix
from jaligner_py.io.matrices import load_matrix
from jaligner_py.io.residues import complete_matrix, validate_residues
from jaligner_py.io.sequence import prepare, read_sequence

__all__ = ["MAX_SEQUENCE_LENGTH", "Alignment", "align", "align_files"]


def _resolve(matrix: str | ScoringMatrix) -> ScoringMatrix:
    return load_matrix(matrix) if isinstance(matrix, str) else matrix


def prepared_matrix(seq_a: str, seq_b: str, matrix: ScoringMatrix) -> ScoringMatrix:
    """Validate residues (ADR 0007/0008) and apply ADR 0010 zero scores."""
    validate_residues(seq_a, matrix, "A")
    validate_residues(seq_b, matrix, "B")
    return complete_matrix(seq_a, seq_b, matrix)


def align(
    seq_a: str,
    seq_b: str,
    *,
    matrix: str | ScoringMatrix,
    gap_open: float,
    gap_extend: float,
) -> Alignment:
    """Align two sequence strings.

    Ported from ``SmithWatermanGotoh.align()``. Contract per ADR 0001 as
    amended by ADR 0011: the sequences are always strings and are never read
    from a file (that is ``align_files()``). ``matrix`` is an already loaded
    ``ScoringMatrix``, a bundled matrix name, or a matrix file path; reading
    that one matrix is the only filesystem access ``align()`` may make, and it
    happens here in the package ``__init__`` (via ``io``), never in ``core/``.
    Input is normalised like the original's ``SequenceParser.prepare()``:
    trimmed, upper-cased, whitespace removed. There are no default penalties,
    as in the original's command line.
    """
    a, b = prepare(seq_a), prepare(seq_b)
    m = _resolve(matrix)
    if a and b:  # empty input is reported by align_sequences (ADR 0006)
        m = prepared_matrix(a, b, m)
    return align_sequences(a, b, m, gap_open, gap_extend)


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
    m = prepared_matrix(a.residues, b.residues, _resolve(matrix))
    return align_sequences(a.residues, b.residues, m, gap_open, gap_extend)
