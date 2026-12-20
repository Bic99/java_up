"""``Float.parseFloat`` for the port: one correctly rounded decimal/hex to float32.

Provenance. The reference is OpenJDK 21.0.13, the JDK that produced the jar
captures; its source (``lib/src.zip``) was read for this module. What is
ported from ``jdk.internal.math.FloatingDecimal`` (the code behind
``Float.parseFloat``), line numbers from that file:

* ``readJavaFormatString`` (1830-2055): trim of chars ``<= ' '`` (1838); sign,
  ``NaN``/``Infinity`` exactly (1845-1865); the hex dispatch on ``0x`` (1866-1872);
  leading zeros skipped and trailing zeros dropped from the digit count
  (1882-1926); ``decExp`` = decimal-point position minus leading zeros, or
  ``nDigits + nTrailZero`` without a point (1946-1962); the exponent loop with
  its int-overflow flag (1967-1994); the exponent bound
  ``expLimit = 324 + nDigits + nTrailZero`` applied *to the exponent value
  against the digit count*, with the ``expVal + decExp < expLimit`` rescue for
  a negative ``decExp``, otherwise ``decExp = +-expLimit`` (1995-2025); the
  single trailing ``f/F/d/D`` rule (2041-2048); zero digits give signed zero
  (2049-2051).
* ``ASCIIToBinaryBuffer.floatValue`` (1404-1698): ``decExponent > 39`` is
  infinity and ``decExponent < -46`` is zero (1502, 1522); more than
  ``SINGLE_MAX_NDIGITS = 200`` digits are replaced by the first 200 plus a
  sticky digit ``1`` (1550-1553). The rest of ``floatValue`` computes the
  correctly rounded float32 of those digits; here that is one exact rational
  rounding (ties to even), so the result never passes through double.
* ``parseHexString`` (2075-2408): the ``HexFloatPattern`` grammar (2062), zero
  significand gives signed zero (2197), an exponent that overflows
  ``Integer.parseInt`` gives infinity/zero by sign (2213-2234), and the float
  rounding of all significand bits with round and sticky (2378-2408), which
  is exact round-to-nearest-even.

Verified against the jar only (not read from source): the ``Float.parseFloat``
entry point end to end on matrix tokens and the CLI penalties, for the probes
pinned in ``tests/unit/io/test_javafloat.py`` (marked as jar captures there).

Accepted, after trimming every character ``<= ' '`` (Java ``String.trim()``):

* an optional sign, then ``NaN`` or ``Infinity`` exactly (no suffix);
* a decimal float: digits with an optional ``.`` (at least one digit overall),
  an optional ``e``/``E`` exponent with an optional sign and one or more digits,
  and an optional ``f``/``F``/``d``/``D`` suffix;
* a hexadecimal float ``0x``/``0X`` hex digits with an optional ``.``, a
  *mandatory* ``p``/``P`` binary exponent (optional sign, decimal digits) and an
  optional ``f``/``F``/``d``/``D`` suffix.

Digits are ASCII only. Overflow gives infinity and underflow gives (signed)
zero, as in Java. The result does not depend on interpreter settings: decimal
``int()`` is only applied to at most 201 digits (hex ``int(..., 16)`` is not
subject to the limit), so Python's int string-conversion limit is never reached.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

_DECIMAL = re.compile(
    r"(?P<int>[0-9]*)(?P<point>\.(?P<frac>[0-9]*))?"
    r"(?:[eE](?P<exp>[+-]?[0-9]+))?(?P<suffix>[fFdD]?)",
    re.ASCII,
)
_HEX = re.compile(
    r"0[xX](?P<int>[0-9a-fA-F]*)(?:\.(?P<frac>[0-9a-fA-F]*))?[pP](?P<exp>[+-]?[0-9]+)[fFdD]?",
    re.ASCII,
)
_FLT_MAX = 3.4028234663852886e38
_BIG_DECIMAL_EXPONENT = 324  # FloatingDecimal.BIG_DECIMAL_EXPONENT
_SINGLE_MAX_DECIMAL_EXPONENT = 38  # FloatingDecimal.SINGLE_MAX_DECIMAL_EXPONENT
_SINGLE_MIN_DECIMAL_EXPONENT = -45  # FloatingDecimal.SINGLE_MIN_DECIMAL_EXPONENT
_SINGLE_MAX_NDIGITS = 200  # FloatingDecimal.SINGLE_MAX_NDIGITS
_REALLY_BIG = 2147483647 // 10  # Integer.MAX_VALUE / 10
_INT_MAX = 2147483647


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


def _exponent_value(digits: str, *, has_suffix: bool) -> tuple[int, bool]:
    """Java's exponent loop (1967-1994): the value and its ``expOverflow`` flag.

    ``digits`` is the unsigned exponent digit string. ``expOverflow`` is set
    when, at the top of any iteration of ``expLoop``, the value so far is
    ``>= Integer.MAX_VALUE / 10``; an iteration also runs for a trailing
    non-digit character, which is why ``has_suffix`` matters.
    """
    s = digits.lstrip("0")
    if len(s) > 12:
        return 0, True
    value = int(s) if s else 0
    prefix = int(s[:-1]) if len(s) > 1 else 0
    overflow = prefix >= _REALLY_BIG or (value >= _REALLY_BIG and has_suffix)
    return value, overflow


def _parse_decimal(body: str, negative: bool, text: str) -> float:
    m = _DECIMAL.fullmatch(body)
    if m is None:
        raise ValueError(f"invalid number {text!r}")
    int_part = m["int"]
    frac_part = m["frac"] or ""
    all_digits = int_part + frac_part
    if not all_digits:
        raise ValueError(f"invalid number {text!r}")  # Java 1947-1952: no digits at all
    n_lead_zero = len(all_digits) - len(all_digits.lstrip("0"))
    rest = all_digits[n_lead_zero:]
    core = rest.rstrip("0")
    n_trail_zero = len(rest) - len(core)
    n_digits = len(core)
    if n_digits == 0:
        return -0.0 if negative else 0.0  # Java 2049-2051 (suffix/exponent already validated)

    if m["point"] is not None:
        dec_exp = len(int_part) - n_lead_zero
    else:
        dec_exp = n_digits + n_trail_zero

    if m["exp"] is not None:
        exp_sign = -1 if m["exp"][0] == "-" else 1
        exp_digits = m["exp"].lstrip("+-")
        exp_val, exp_overflow = _exponent_value(exp_digits, has_suffix=bool(m["suffix"]))
        exp_limit = _BIG_DECIMAL_EXPONENT + n_digits + n_trail_zero
        if exp_overflow or exp_val > exp_limit:
            if not exp_overflow and exp_sign == 1 and dec_exp < 0 and exp_val + dec_exp < exp_limit:
                dec_exp += exp_val
            else:
                dec_exp = exp_sign * exp_limit
        else:
            dec_exp += exp_sign * exp_val

    # floatValue(): 1502 and 1522.
    if dec_exp > _SINGLE_MAX_DECIMAL_EXPONENT + 1:
        return -math.inf if negative else math.inf
    if dec_exp < _SINGLE_MIN_DECIMAL_EXPONENT - 1:
        return -0.0 if negative else 0.0

    if n_digits > _SINGLE_MAX_NDIGITS:  # floatValue(): 1550-1553 (sticky digit)
        core = core[:_SINGLE_MAX_NDIGITS] + "1"
        n_digits = _SINGLE_MAX_NDIGITS + 1
    exact = Fraction(int(core)) * Fraction(10) ** (dec_exp - n_digits)
    result = _round_to_float32(exact)
    return -result if negative else result


def _parse_hex(body: str, negative: bool, text: str) -> float:
    m = _HEX.fullmatch(body)
    if m is None or not (m["int"] or m["frac"]):
        raise ValueError(f"invalid number {text!r}")
    frac = m["frac"] or ""
    significand = (m["int"] + frac).lstrip("0")
    if not significand:
        return -0.0 if negative else 0.0  # Java 2197
    positive_exponent = m["exp"][0] != "-"
    exp_digits = m["exp"].lstrip("+-").lstrip("0")
    if len(exp_digits) > 10 or (exp_digits and int(exp_digits) > _INT_MAX):
        # Integer.parseInt overflow (2213-2234): infinity or zero by exponent sign.
        if positive_exponent:
            return -math.inf if negative else math.inf
        return -0.0 if negative else 0.0
    raw = int(exp_digits) if exp_digits else 0
    exp2 = (raw if positive_exponent else -raw) - 4 * len(frac)
    mantissa = int(significand, 16)
    top = mantissa.bit_length() + exp2  # value lies in [2**(top-1), 2**top)
    if top - 1 > 130:
        result = math.inf
    elif top - 1 < -160:
        result = 0.0
    else:
        exact = Fraction(mantissa * 2**exp2) if exp2 >= 0 else Fraction(mantissa, 2**-exp2)
        result = _round_to_float32(exact)
    return -result if negative else result


def parse_float32(text: str) -> float:
    """Parse ``text`` like ``Float.parseFloat``; raise ``ValueError`` if Java would throw.

    Ported from ``FloatingDecimal.readJavaFormatString`` / ``parseHexString``
    (see the module docstring for the exact line ranges). Returns the float32
    value as a Python float.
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
        return _parse_hex(body, negative, text)
    return _parse_decimal(body, negative, text)
