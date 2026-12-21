"""Residue validation against the loaded matrix.

Ported from the whitelist in ``SequenceParser.prepare()``
(``A B C D E F G H I K L M N P Q R S T U V W Y Z X - *``) and
``MatrixLoader``'s zero-initialised ``float[127][127]``, as amended by
ADR 0007, 0008 and 0010:

* ``-``: rejected with ``GapCharacterInInputError`` unless the matrix defines it
  (ADR 0008);
* a residue the matrix defines: accepted, scored from the matrix;
* a residue the original's whitelist accepts but the matrix does not define
  (``U`` in BLOSUM62/BLOSUM50): accepted and scored 0.0 against every residue,
  itself included, as the original did (ADR 0010);
* anything else (``J``, ``O``, digits, ...): ``UnknownResidueError`` naming the
  character, its 1-based position and the matrix (ADR 0007).
"""

from __future__ import annotations

from jaligner_py.core.scoring import ScoringMatrix
from jaligner_py.errors import GapCharacterInInputError, UnknownResidueError

LEGACY_WHITELIST = frozenset("ABCDEFGHIKLMNPQRSTUVWYZX*")


def validate_residues(seq: str, matrix: ScoringMatrix, label: str) -> None:
    """Raise for any residue of ``seq`` the port must not score.

    Ported from the character whitelist in ``SequenceParser.prepare()``, as
    amended by ADR 0007 (J/O), ADR 0008 (``-``) and ADR 0010 (whitelisted
    residues absent from the matrix).
    """
    for position, residue in enumerate(seq, start=1):
        if matrix.defines(residue):
            continue
        if residue == "-":
            raise GapCharacterInInputError(
                f"sequence {label}: gap character '-' at position {position}; matrix "
                f"{matrix.name!r} does not define it. If the input came from an existing "
                "alignment, strip the gap characters first."
            )
        if residue not in LEGACY_WHITELIST:
            raise UnknownResidueError(
                f"sequence {label}: residue {residue!r} at position {position} is not "
                f"defined by matrix {matrix.name!r}; use a matrix that defines it."
            )


def complete_matrix(seq_a: str, seq_b: str, matrix: ScoringMatrix) -> ScoringMatrix:
    """Return ``matrix`` plus 0.0 for pairs involving a whitelisted, undefined residue (ADR 0010).

    Only pairs between residues of ``seq_a`` (rows) and ``seq_b`` (columns) are
    added. Call after ``validate_residues`` on both sequences.
    """
    extra: dict[tuple[str, str], float] = {}
    for r in set(seq_a):
        for c in set(seq_b):
            if (r, c) not in matrix.scores and (not matrix.defines(r) or not matrix.defines(c)):
                extra[(r, c)] = 0.0
    if not extra:
        return matrix
    return ScoringMatrix(matrix.name, {**matrix.scores, **extra})
