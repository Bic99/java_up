"""Alignment output formatting.

Ported from ``jaligner.Alignment.getSummary()`` and ``jaligner.formats.Pair``.
Differences from the original: lines end in ``\\n`` on every platform (the Java
used the platform separator), and a missing sequence name prints as ``""`` in
the pair block where the original threw a ``NullPointerException``.
"""

from __future__ import annotations

from decimal import ROUND_HALF_EVEN, Decimal

from jaligner_py.core.alignment import Alignment
from jaligner_py.core.scoring import to_float32

_NAME_WIDTH = 13
_POSITION_WIDTH = 6
_SEQUENCE_WIDTH = 50


def java_float_str(x: float) -> str:
    """Format a float32 like ``Float.toString`` (shortest digits that round-trip)."""
    if x != x:
        return "NaN"
    if x in (float("inf"), float("-inf")):
        return "Infinity" if x > 0 else "-Infinity"
    if x == 0:
        return "-0.0" if str(x).startswith("-") else "0.0"
    digits = ""
    for precision in range(1, 10):
        digits = f"{x:.{precision - 1}e}"
        if to_float32(float(digits)) == x:
            break
    mantissa, exp = digits.split("e")
    exponent = int(exp)
    sign = "-" if mantissa.startswith("-") else ""
    mantissa = mantissa.lstrip("-").replace(".", "")
    if -3 <= exponent < 7:
        if exponent >= 0:
            mantissa = mantissa.ljust(exponent + 1, "0")
            whole, frac = mantissa[: exponent + 1], mantissa[exponent + 1 :] or "0"
        else:
            whole, frac = "0", "0" * (-exponent - 1) + mantissa
        return f"{sign}{whole}.{frac}"
    frac = mantissa[1:] or "0"
    return f"{sign}{mantissa[0]}.{frac}E{exponent}"


def _percent(numerator: int, length: int) -> str:
    """``DecimalFormat("0.00%")`` of ``numerator / (float) length`` (HALF_EVEN)."""
    ratio = Decimal(to_float32(numerator / length)) * 100 if length else Decimal("NaN")
    if ratio.is_nan():
        return "NaN"
    return f"{ratio.quantize(Decimal('0.01'), rounding=ROUND_HALF_EVEN)}%"


def summary(
    alignment: Alignment,
    *,
    name_a: str | None,
    name_b: str | None,
    length_a: int,
    length_b: int,
    matrix_name: str,
    gap_open: float,
    gap_extend: float,
) -> str:
    """Ported from ``Alignment.getSummary()``."""
    length = alignment.length
    score = Decimal(alignment.score).quantize(Decimal("0.01"), rounding=ROUND_HALF_EVEN)
    rows = [
        f"Sequence #1: {name_a}",
        f"Sequence #2: {name_b}",
        f"Length #1: {length_a}",
        f"Length #2: {length_b}",
        f"Matrix: {matrix_name}",
        f"Gap open: {java_float_str(to_float32(gap_open))}",
        f"Gap extend: {java_float_str(to_float32(gap_extend))}",
        f"Length: {length}",
        f"Identity: {alignment.identity}/{length} ({_percent(alignment.identity, length)})",
        f"Similarity: {alignment.similarity}/{length} ({_percent(alignment.similarity, length)})",
        f"Gaps: {alignment.gaps}/{length} ({_percent(alignment.gaps, length)})",
        f"Score: {score}",
    ]
    return "\n".join(rows) + "\n"


def _adjust_name(name: str) -> str:
    return name[:_NAME_WIDTH].ljust(_NAME_WIDTH)


def _adjust_position(position: int) -> str:
    text = str(position)
    return text[-_POSITION_WIDTH:].rjust(_POSITION_WIDTH)


def pair_format(alignment: Alignment, name_a: str | None, name_b: str | None) -> str:
    """Ported from ``jaligner.formats.Pair.format()``."""
    seq1, seq2, markup = alignment.aligned_a, alignment.aligned_b, alignment.markup
    length = min(len(seq1), len(seq2))
    n1 = _adjust_name(name_a or "")
    n2 = _adjust_name(name_b or "")
    pre_markup = " " * (_NAME_WIDTH + 1 + _POSITION_WIDTH + 1)
    position1 = 1 + alignment.start_a
    position2 = 1 + alignment.start_b
    out: list[str] = []
    i = 0
    while i * _SEQUENCE_WIDTH < length:
        old1, old2 = position1, position2
        line = min((i + 1) * _SEQUENCE_WIDTH, length)
        lo = i * _SEQUENCE_WIDTH
        for j in range(lo, line):
            c1, c2 = seq1[j], seq2[j]
            if c1 == c2:
                position1 += 1
                position2 += 1
            elif c1 == "-":
                position2 += 1
            elif c2 == "-":
                position1 += 1
            else:
                position1 += 1
                position2 += 1
        out.append(
            f"{n1} {_adjust_position(old1)} {seq1[lo:line]} {_adjust_position(position1 - 1)}\n"
        )
        out.append(f"{pre_markup}{markup[lo:line]}\n")
        out.append(
            f"{n2} {_adjust_position(old2)} {seq2[lo:line]} {_adjust_position(position2 - 1)}\n"
        )
        out.append("\n")
        i += 1
    return "".join(out)
