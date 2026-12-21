"""Scoring matrix representation (sparse truth, dense hot-path table).

Ported from ``jaligner.matrix.Matrix`` (``float[127][127] scores``), redesigned
per ADR 0004: the dense array's zero default cannot tell "defined as 0.0" from
"never defined", so the truth lives in a sparse mapping and an undefined pair
raises ``UndefinedResiduePairError``.

``Matrix.scores[a][b]`` in the Java is indexed ``[row residue][column
residue]``. The sparse mapping here is keyed ``(row, column)`` identically, so
asymmetric matrices keep both directions independently.
"""

from __future__ import annotations

import math
import struct
from collections.abc import Mapping
from dataclasses import dataclass

from jaligner_py.errors import UndefinedResiduePairError

_FLT_MAX = 3.4028234663852886e38


def to_float32(x: float) -> float:
    """Round a Python float to the nearest IEEE-754 single (Java ``float``).

    The legacy code stores every score in ``float``; values such as ``0.1`` are
    not representable and must be rounded the same way to reproduce its sums.
    Ported from the implicit ``float`` typing in ``SmithWatermanGotoh.construct``.
    """
    if math.isnan(x) or math.isinf(x):
        return x
    try:
        return float(struct.unpack("f", struct.pack("f", x))[0])
    except OverflowError:
        return math.copysign(math.inf, x) if abs(x) > _FLT_MAX else x


@dataclass(frozen=True)
class ScoringMatrix:
    """A named scoring matrix.

    ``scores`` maps ``(row_residue, column_residue)`` to a float32-rounded
    score. Only pairs present in the source file are keys (ADR 0004).
    """

    name: str
    scores: Mapping[tuple[str, str], float]

    def score(self, a: str, b: str) -> float:
        """Return ``scores[a][b]`` or raise for a pair the matrix never defined.

        Replaces ``Matrix.getScore(char, char)``, which returned ``0.0`` for
        undefined pairs.
        """
        try:
            return self.scores[(a, b)]
        except KeyError:
            raise UndefinedResiduePairError(
                f"matrix {self.name!r} defines no score for residue pair ({a!r}, {b!r})"
            ) from None

    def defines(self, residue: str) -> bool:
        """True when the matrix has both a row and a column for ``residue``.

        Used by ADR 0007 (J/O) and ADR 0008 (``-``): a residue is acceptable
        exactly when the matrix can score it against itself.
        """
        return (residue, residue) in self.scores

    def dense_table(
        self, rows: str, cols: str
    ) -> tuple[dict[str, int], dict[str, int], list[list[float]]]:
        """Build the dense lookup used by the DP loop.

        ``rows`` are the residues of sequence 1 (Java ``scores[a1[i-1]]``) and
        ``cols`` those of sequence 2 (``[a2[j-1]]``). Derived from ``scores`` in
        one place so the two representations cannot drift (ADR 0004). Raises
        ``UndefinedResiduePairError`` if any needed pair is undefined, so the DP
        loop never meets a missing pair.
        """
        row_alphabet = sorted(set(rows))
        col_alphabet = sorted(set(cols))
        row_index = {c: n for n, c in enumerate(row_alphabet)}
        col_index = {c: n for n, c in enumerate(col_alphabet)}
        table = [[self.score(r, c) for c in col_alphabet] for r in row_alphabet]
        return row_index, col_index, table
