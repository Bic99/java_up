"""The ``Alignment`` result and the core alignment driver.

Ported from ``jaligner.Alignment`` (fields) and ``SmithWatermanGotoh.align()``.
"""

from __future__ import annotations

from dataclasses import dataclass

from jaligner_py.core.matrix import construct
from jaligner_py.core.scoring import ScoringMatrix, to_float32
from jaligner_py.core.traceback import traceback
from jaligner_py.errors import EmptySequenceError, SequenceTooLongError

#: Maximum prepared residues per sequence (ADR 0012, Q-07). Within it none of the
#: original's short / int / heap failures can occur.
MAX_SEQUENCE_LENGTH = 5000


@dataclass(frozen=True)
class Alignment:
    """A local alignment (ADR 0001 public result type).

    ``score`` is the best cell value (float32 precision, as in the Java).
    ``length`` is the length of the aligned strings (Java ``LEN``). ``markup``,
    ``start_a`` and ``start_b`` are additional fields needed to reproduce the
    original's pair-format report; ``start_*`` are 0-based offsets.
    """

    score: float
    identity: int
    similarity: int
    gaps: int
    length: int
    aligned_a: str
    aligned_b: str
    markup: str = ""
    start_a: int = 0
    start_b: int = 0


def align_sequences(
    seq_a: str,
    seq_b: str,
    matrix: ScoringMatrix,
    gap_open: float,
    gap_extend: float,
) -> Alignment:
    """Smith-Waterman local alignment with Gotoh affine gaps.

    Ported from ``SmithWatermanGotoh.align(Sequence, Sequence, Matrix, float,
    float)``. A gap of length ``L`` costs ``gap_open + (L - 1) x gap_extend``
    (ADR 0002; the Javadoc's ``open + L x extend`` is defective). Sequences
    must already be parsed and upper-cased; this function does no parsing.

    Raises ``EmptySequenceError`` for an empty sequence (ADR 0006: the original
    returned ``-Infinity``) and ``UndefinedResiduePairError`` for a residue pair
    the matrix does not define (ADR 0004), and ``SequenceTooLongError`` when
    either sequence exceeds ``MAX_SEQUENCE_LENGTH`` (ADR 0012; checked before any
    DP array is allocated).
    """
    for label, seq in (("A", seq_a), ("B", seq_b)):
        if not seq:
            raise EmptySequenceError(f"sequence {label} is empty")
    for label, seq in (("A", seq_a), ("B", seq_b)):
        if len(seq) > MAX_SEQUENCE_LENGTH:
            raise SequenceTooLongError(
                f"sequence {label} has {len(seq)} residues, over the maximum of "
                f"{MAX_SEQUENCE_LENGTH} (sequence A: {len(seq_a)}, "
                f"sequence B: {len(seq_b)}); see ADR 0012"
            )
    o = to_float32(gap_open)
    e = to_float32(gap_extend)
    row_index, col_index, table = matrix.dense_table(seq_a, seq_b)
    dp = construct(seq_a, seq_b, table, row_index, col_index, o, e)
    tb = traceback(seq_a, seq_b, matrix, dp)
    return Alignment(
        score=dp.cell.score,
        identity=tb.identity,
        similarity=tb.similarity,
        gaps=tb.gaps,
        length=len(tb.aligned_a),
        aligned_a=tb.aligned_a,
        aligned_b=tb.aligned_b,
        markup=tb.markup,
        start_a=tb.start_a,
        start_b=tb.start_b,
    )
