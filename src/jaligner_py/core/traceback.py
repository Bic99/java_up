"""Traceback direction rule and the walk back through the DP matrices.

Ported from the direction assignment in ``SmithWatermanGotoh.construct()`` and
from ``SmithWatermanGotoh.traceback()``.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import TYPE_CHECKING

from jaligner_py.core.scoring import ScoringMatrix

if TYPE_CHECKING:
    from jaligner_py.core.matrix import DPMatrices

GAP = "-"  # Alignment.GAP
MARK_IDENTITY = "|"  # Markups.IDENTITY
MARK_SIMILARITY = ":"  # Markups.SIMILARITY
MARK_GAP = " "  # Markups.GAP
MARK_MISMATCH = "."  # Markups.MISMATCH


class Direction(IntEnum):
    """Traceback directions. Values are those of ``jaligner.Directions`` (ADR 0003)."""

    STOP = 0
    LEFT = 1
    DIAGONAL = 2
    UP = 3


_STOP = Direction.STOP
_DIAGONAL = Direction.DIAGONAL
_UP = Direction.UP
_LEFT = Direction.LEFT


def choose_direction(v: float, f: float, g: float) -> Direction:
    """Pick the traceback direction of a cell. Precedence: STOP > DIAGONAL > UP > LEFT.

    Ported from::

        if (v[j] == 0)        pointers[l] = Directions.STOP;
        else if (v[j] == f)   pointers[l] = Directions.DIAGONAL;
        else if (v[j] == g[j]) pointers[l] = Directions.UP;
        else                  pointers[l] = Directions.LEFT;

    ``v`` is the stored cell value; ``f`` and ``g`` are the stored diagonal and
    vertical-gap candidates it was selected from. Exact ``==`` is correct here
    and must not be given a tolerance (ADR 0003): ``v`` was *assigned* from one
    of ``f``, ``g``, ``h`` or ``0`` by ``maximum()``, so equal values are
    bit-identical, and a tolerance would change which move wins a tie.
    Anything that is neither STOP, DIAGONAL nor UP is LEFT (the horizontal gap).
    """
    # Walked in precedence order: STOP, DIAGONAL, UP, then LEFT by elimination.
    if v == 0.0:
        return _STOP
    if v == f:
        return _DIAGONAL
    if v == g:
        return _UP
    return _LEFT


@dataclass(frozen=True)
class TracebackResult:
    """What ``SmithWatermanGotoh.traceback()`` stores on its ``Alignment``.

    ``start_a`` / ``start_b`` are the Java ``start1`` / ``start2``: the 0-based
    offset in each sequence where the local alignment begins.
    """

    aligned_a: str
    aligned_b: str
    markup: str
    start_a: int
    start_b: int
    identity: int
    similarity: int
    gaps: int


def traceback(a1: str, a2: str, matrix: ScoringMatrix, dp: DPMatrices) -> TracebackResult:
    """Walk the pointers back from the best cell.

    Ported from ``SmithWatermanGotoh.traceback()``. ``i`` and ``j`` are 1-based
    matrix coordinates, so the residues are ``a1[i - 1]`` and ``a2[j - 1]``; the
    Java's ``a1[--i]`` is "decrement, then index", which is the same residue.
    ``k`` is ``i * n``, the flat offset of row ``i``.
    """
    n = dp.n
    pointers = dp.pointers
    reversed1: list[str] = []
    reversed2: list[str] = []
    reversed3: list[str] = []
    identity = 0
    similarity = 0
    gaps = 0

    i = dp.cell.row  # traceback start row
    j = dp.cell.col  # traceback start col
    k = i * n

    while True:
        direction = Direction(pointers[k + j])
        if direction is Direction.UP:
            for _ in range(dp.vertical_gap_sizes[k + j]):
                i -= 1
                reversed1.append(a1[i])
                reversed2.append(GAP)
                reversed3.append(MARK_GAP)
                k -= n
                gaps += 1
        elif direction is Direction.DIAGONAL:
            i -= 1
            j -= 1
            c1 = a1[i]
            c2 = a2[j]
            k -= n
            reversed1.append(c1)
            reversed2.append(c2)
            if c1 == c2:
                reversed3.append(MARK_IDENTITY)
                identity += 1
                similarity += 1
            elif matrix.score(c1, c2) > 0:
                reversed3.append(MARK_SIMILARITY)
                similarity += 1
            else:
                reversed3.append(MARK_MISMATCH)
        elif direction is Direction.LEFT:
            for _ in range(dp.horizontal_gap_sizes[k + j]):
                reversed1.append(GAP)
                j -= 1
                reversed2.append(a2[j])
                reversed3.append(MARK_GAP)
                gaps += 1
        else:  # Direction.STOP
            break

    return TracebackResult(
        aligned_a="".join(reversed(reversed1)),
        aligned_b="".join(reversed(reversed2)),
        markup="".join(reversed(reversed3)),
        start_a=i,
        start_b=j,
        identity=identity,
        similarity=similarity,
        gaps=gaps,
    )
