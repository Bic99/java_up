"""``Float.parseFloat`` for the port: one correctly rounded decimal/hex to float32.

Ported from ``java.lang.Float.parseFloat(String)`` (``FloatingDecimal.
readJavaFormatString``), whose grammar and rounding are reproduced as follows.

Accepted, after trimming every character ``<= ' '`` (Java ``String.trim()``):

* an optional sign, then ``NaN`` or ``Infinity`` exactly (no suffix);
* a decimal float: digits with an optional ``.`` (at least one digit overall),
  an optional ``e``/``E`` exponent with an optional sign and one or more digits,
  and an optional ``f``/``F``/``d``/``D`` suffix;
* a hexadecimal float ``0x``/``0X`` hex digits with an optional ``.``, a
  *mandatory* ``p``/``P`` binary exponent (optional sign, decimal digits) and an
  optional ``f``/``F``/``d``/``D`` suffix.

Digits are ASCII only. The value is rounded to float32 exactly once, from the
exact rational value, ties to even (a decimal that lies just off a float32
midpoint must not be rounded to double first). Overflow gives infinity and
underflow gives (signed) zero, as in Java.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

_DECIMAL = re.compile(
    r"(?P<int>[0-9]*)(?:\.(?P<frac>[0-9]*))?(?:[eE](?P<exp>[+-]?[0-9]+))?[fFdD]?",
    re.ASCII,
)
_HEX = re.compile(
    r"0[xX](?P<int>[0-9a-fA-F]*)(?:\.(?P<frac>[0-9a-fA-F]*))?[pP](?P<exp>[+-]?[0-9]+)[fFdD]?",
    re.ASCII,
)
_FLT_MAX = 3.4028234663852886e38
_EXP_CLAMP = 100_000  # beyond this every non-zero value is already inf or 0 in float32


def _clamp(exp: int) -> int:
    return max(-_EXP_CLAMP, min(_EXP_CLAMP, exp))


def _round_to_float32(x: Fraction) -> float:
    """Round a positive exact rational to the nearest float32, ties to even."""
    e = x.numerator.bit_length() - x.denominator.bit_length()
    if x < Fraction(2) ** e:
        e -= 1  # now 2**e <= x < 2**(e + 1)
    if e > 130:
        return math.inf
    if e < -160:
        return 0.0
    ulp_exp = max(e, -126) - 23  # float32: 24 significant bits, subnormals below 2**-126
    q = x / Fraction(2) ** ulp_exp
    n, rem = divmod(q.numerator, q.denominator)
    twice = 2 * rem
    if twice > q.denominator or (twice == q.denominator and n % 2 == 1):
        n += 1
    value = math.ldexp(n, ulp_exp)
    return math.inf if value > _FLT_MAX else value


def parse_float32(text: str) -> float:
    """Parse ``text`` like ``Float.parseFloat``; raise ``ValueError`` if Java would throw.

    Ported from ``java.lang.Float.parseFloat(String)``. Returns the float32 value
    as a Python float.
    """
    s = text.strip("".join(chr(c) for c in range(33)))
    if not s:
        raise ValueError(f"invalid number {text!r}")
    negative = s[0] == "-"
    body = s[1:] if s[0] in "+-" else s
    if body == "NaN":
        return math.nan
    if body == "Infinity":
        return -math.inf if negative else math.inf

    if body[:2] in ("0x", "0X"):
        m = _HEX.fullmatch(body)
        if m is None or not (m["int"] or m["frac"]):
            raise ValueError(f"invalid number {text!r}")
        frac = m["frac"] or ""
        digits = (m["int"] or "") + frac
        mantissa = int(digits, 16)
        exp2 = _clamp(int(m["exp"])) - 4 * len(frac)
        exact = Fraction(mantissa) * Fraction(2) ** exp2
    else:
        m = _DECIMAL.fullmatch(body)
        if m is None or not (m["int"] or m["frac"]):
            raise ValueError(f"invalid number {text!r}")
        frac = m["frac"] or ""
        mantissa = int((m["int"] or "") + frac)
        exp10 = _clamp(int(m["exp"] or "0")) - len(frac)
        exact = Fraction(mantissa) * Fraction(10) ** exp10

    result = 0.0 if exact == 0 else _round_to_float32(exact)
    return -result if negative else result
