"""Dynamic-programming matrix construction.

Ported from ``SmithWatermanGotoh.construct()`` and ``maximum()``.

Index mapping (kept explicit, not clever). The Java indexes the DP matrices
from 1 and the sequences from 0:

* ``i`` runs ``1..m-1`` where ``m = len(a) + 1``; residue of sequence 1 is
  ``a1[i - 1]``.
* ``j`` runs ``1..n-1`` where ``n = len(b) + 1``; residue of sequence 2 is
  ``a2[j - 1]``.
* Row 0 and column 0 are the boundary: score 0, direction STOP.
* The flat traceback index of cell ``(i, j)`` is ``l = i * n + j`` (Java ``k + j``
  with ``k = i * n``).

Affine gaps (ADR 0002). The Javadoc of the original says a gap of length ``L``
costs ``open + L x extend``. The code, ported here, charges
``open + (L - 1) x extend``: a new gap is ``v[j] - o`` (no extend term) and
extending is ``g[j] - e``. The port follows the code. The Javadoc is defective.

The ``max(0, ...)`` floor (Smith-Waterman local alignment): the cell value
``v[j]`` is clamped at 0 by ``maximum(f, g[j], h, 0)``. The gap matrices ``g``
and ``h`` are NOT clamped: they start at ``-inf`` and only ever take ``g - e`` or
``v - o``; ``v`` already carries the floor.

Precision. The Java stores every score in a 32-bit ``float``. With penalties and
matrix entries that are small multiples of 1/64 every intermediate sum is exact
in a 32-bit float and therefore identical in a Python double; in that case the
loop runs with no rounding. For any other input every arithmetic result is
rounded to float32 (``to_float32``), reproducing the Java sums bit for bit.
"""

from __future__ import annotations

import math
from array import array
from collections.abc import Callable
from dataclasses import dataclass

from jaligner_py.core.scoring import to_float32
from jaligner_py.core.traceback import Direction, choose_direction

_NEG_INF = float("-inf")
_EXACT_STEP = 64  # values that are multiples of 1/64 add exactly in float32


@dataclass
class Cell:
    """The cell where the traceback starts. Ported from ``jaligner.Cell``."""

    row: int = 0
    col: int = 0
    score: float = _NEG_INF


@dataclass
class DPMatrices:
    """Everything ``construct`` produces for the traceback.

    ``pointers``, ``vertical_gap_sizes`` and ``horizontal_gap_sizes`` are flat
    ``m * n`` arrays indexed ``i * n + j`` like the Java ``byte[]``/``short[]``.

    Ported from the locals ``pointers``, ``sizesOfVerticalGaps``,
    ``sizesOfHorizontalGaps`` and ``cell`` that ``SmithWatermanGotoh.construct()``
    fills and hands to ``traceback()``.
    """

    n: int
    pointers: bytearray
    vertical_gap_sizes: array[int]
    horizontal_gap_sizes: array[int]
    cell: Cell


def maximum(a: float, b: float, c: float, d: float) -> float:
    """Maximum of four numbers. Ported from ``SmithWatermanGotoh.maximum()``.

    Reproduces the Java branch order exactly (it only matters for NaN).
    """
    if a > b:
        if a > c:
            return a if a > d else d
        return c if c > d else d
    if b > c:
        return b if b > d else d
    return c if c > d else d


def _is_exact(values: list[float], bound: int) -> bool:
    """True when every sum reachable in the DP is exact in float32.

    Requires finite values that are multiples of 1/64 and a total magnitude
    below 2**24 / 64 units, so no intermediate needs more than 24 mantissa bits.
    """
    if not all(math.isfinite(v) and v * _EXACT_STEP == int(v * _EXACT_STEP) for v in values):
        return False
    biggest = max((abs(v) for v in values), default=0.0)
    return bound * biggest * _EXACT_STEP < 2**24


def construct(
    a1: str,
    a2: str,
    table: list[list[float]],
    row_index: dict[str, int],
    col_index: dict[str, int],
    o: float,
    e: float,
) -> DPMatrices:
    """Fill the DP matrices and the traceback directions.

    Ported from ``SmithWatermanGotoh.construct()``. ``table`` is the dense score
    lookup from ``ScoringMatrix.dense_table`` (ADR 0004); ``o`` and ``e`` are
    the open and extend penalties, already float32 values.
    """
    m = len(a1) + 1
    n = len(a2) + 1

    # byte[] pointers = new byte[m * n]; boundaries are STOP (== 0), which is
    # what a zero-filled bytearray already holds.
    pointers = bytearray(m * n)
    # short[] sizesOf{Vertical,Horizontal}Gaps, initialised to 1.
    # Java's short wraps above 32,767; array("l") does not. ADR 0012 caps each
    # sequence at 5,000 residues, so no gap can exceed 32,767 and m * n (at most
    # about 25,000,000) cannot overflow: the storage choice is not a behavioural
    # difference.
    vertical_sizes = array("l", [1]) * (m * n)
    horizontal_sizes = array("l", [1]) * (m * n)

    flat = [x for row in table for x in row] + [o, e]
    rnd: Callable[[float], float]
    if _is_exact(flat, m + n + 2):
        rnd = float  # identity on floats; sums are exact already
    else:
        rnd = to_float32

    g = [_NEG_INF] * n  # score if xi aligns to a gap after yi
    v = [0.0] * n  # best score of alignment x1..xi to y1..yi
    cell = Cell()

    for i in range(1, m):
        h = _NEG_INF  # score if yi aligns to a gap after xi
        v_diagonal = v[0]
        table_row = table[row_index[a1[i - 1]]]
        k = i * n
        for j in range(1, n):
            l = k + j  # noqa: E741  (the Java's own name for the flat index)
            similarity_score = table_row[col_index[a2[j - 1]]]

            # Fill the matrices
            f = rnd(v_diagonal + similarity_score)

            g1 = rnd(g[j] - e)
            g2 = rnd(v[j] - o)
            if g1 > g2:
                g[j] = g1
                vertical_sizes[l] = vertical_sizes[l - n] + 1
            else:
                g[j] = g2

            h1 = rnd(h - e)
            h2 = rnd(v[j - 1] - o)
            if h1 > h2:
                h = h1
                horizontal_sizes[l] = horizontal_sizes[l - 1] + 1
            else:
                h = h2

            v_diagonal = v[j]
            v[j] = vj = maximum(f, g[j], h, 0.0)

            # Determine the traceback direction (ADR 0003)
            pointers[l] = choose_direction(vj, f, g[j])

            # Set the traceback start at the current cell i, j and score
            if vj > cell.score:
                cell.row = i
                cell.col = j
                cell.score = vj

    return DPMatrices(n, pointers, vertical_sizes, horizontal_sizes, cell)


__all__ = ["Cell", "DPMatrices", "Direction", "construct", "maximum"]
