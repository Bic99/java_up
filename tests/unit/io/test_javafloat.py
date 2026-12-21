"""JA-07: numbers are read like ``Float.parseFloat`` (single rounding, hex floats)."""

from __future__ import annotations

import math
import os
import struct
import subprocess
import sys
from pathlib import Path

import pytest

from jaligner_py import align
from jaligner_py.cli import main
from jaligner_py.errors import MatrixError
from jaligner_py.io.javafloat import parse_float32
from jaligner_py.io.matrices import parse_matrix

DBLROUND = "1.000000059604644775390625000000001"  # just above a float32 rounding midpoint


def test_decimal_just_above_a_float32_midpoint_rounds_up_once() -> None:
    """Rounding via double first gives 1.0; Java (and the jar) give 1.0000001."""
    assert float(DBLROUND) == 1.0000000596046448  # the double is exactly the midpoint
    assert parse_float32(DBLROUND) == 1.00000011920928955078125


def test_dblround_matrix_scores_like_the_jar() -> None:
    """Jar capture (matrix file A / A DBLROUND, A vs A): SCORE=1.0000001."""
    matrix = parse_matrix("DBLROUND", f"A\nA {DBLROUND}\n")
    result = align("A", "A", matrix=matrix, gap_open=10.0, gap_extend=0.5)
    assert result.score == 1.00000011920928955078125


def test_hex_float_matrix_scores_like_the_jar() -> None:
    """Jar capture: ``A B / A 0x1p3 0x.8p1f / B -0x1.8P-1 2``, AB vs AB: SCORE=10.0."""
    matrix = parse_matrix("HEXM", "A B\nA 0x1p3 0x.8p1f\nB -0x1.8P-1 2\n")
    assert matrix.score("A", "A") == 8.0
    assert matrix.score("A", "B") == 1.0
    assert matrix.score("B", "A") == -0.75
    assert align("AB", "AB", matrix=matrix, gap_open=10.0, gap_extend=0.5).score == 10.0


def test_decimal_with_double_suffix_matches_the_jar() -> None:
    """Jar capture: ``A / A 1.5e-1d``, A vs A: SCORE=0.15."""
    m = parse_matrix("M2", "A\nA 1.5e-1d\n")
    assert m.score("A", "A") == struct.unpack("f", struct.pack("f", 0.15))[0]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("0x1p3", 8.0),
        ("0X1P3", 8.0),
        ("0x1.8p1", 3.0),
        ("0x.8p1", 1.0),
        ("0x1.p0", 1.0),
        ("-0x1p-1d", -0.5),
        ("+.5", 0.5),
        ("5.", 5.0),
        ("1.5F", 1.5),
        ("1e2", 100.0),
        (" 2 ", 2.0),
        ("3.4028235e38", 3.4028234663852886e38),  # Float.MAX_VALUE
        ("1.4e-45", 1.401298464324817e-45),  # Float.MIN_VALUE
        ("1e39", math.inf),
        ("-1e39", -math.inf),
        ("7e-46", 0.0),
        ("Infinity", math.inf),
        ("-Infinity", -math.inf),
    ],
)
def test_accepted_forms(text: str, expected: float) -> None:
    assert parse_float32(text) == expected


def test_nan_and_negative_zero() -> None:
    assert math.isnan(parse_float32("NaN"))
    assert math.copysign(1.0, parse_float32("-0.0")) == -1.0
    assert math.copysign(1.0, parse_float32("-1e-50")) == -1.0


@pytest.mark.parametrize(
    "text",
    ["", "e5", ".", "1e", "1e+", "0x1", "0x.p1", "0xp1", "NaNf", "Infinityd", "1 2", "1_0", "١"],
)
def test_rejected_forms(text: str) -> None:
    with pytest.raises(ValueError):
        parse_float32(text)


def test_ties_round_to_even() -> None:
    # 1 + 2**-24 is exactly half way between 1.0 and 1 + 2**-23.
    assert parse_float32("0x1.000001p0") == 1.0
    assert parse_float32("0x1.000003p0") == 1.0 + 2**-22  # tie to the even neighbour


def test_bad_matrix_number_is_a_matrix_error() -> None:
    with pytest.raises(MatrixError):
        parse_matrix("bad", "A\nA 0x1\n")


def test_cli_gap_penalties_use_the_single_rounding(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The report prints the float32 penalty; hex floats are accepted like Java."""
    fa, fb = tmp_path / "a.fasta", tmp_path / "b.fasta"
    fa.write_text(">a\nAC\n", encoding="utf-8")
    fb.write_text(">b\nAC\n", encoding="utf-8")
    assert main([str(fa), str(fb), "BLOSUM62", "0x1.4p3", "0x1p-1"]) == 0
    out = capsys.readouterr().out
    assert "Gap open: 10.0" in out
    assert "Gap extend: 0.5" in out


# --- JAR CAPTURES: long tokens and the reviewer's agreeing probes (review 2) ---------
# Each value below was produced by the jar (OpenJDK 21.0.13) for the matrix file
# "A\nA <token>\n", A vs A, gap 10.0/0.5: the SCORE is Float.parseFloat(token).
# Long tokens are generated in code. Expected values are the jar's SCORE lines.

_MID = "1.000000059604644775390625"  # exactly half way between 1.0 and 1.0000001f
_F1 = 1.00000011920928955078125  # the float32 printed as 1.0000001


def _jar_probes() -> list[tuple[str, str, float]]:
    return [
        # long decimals (jar: LONGDEC5000, LONGSTICKY, LONGTIE, LEADZERODEC)
        ("LONGDEC5000", "1." + "0" * 5000, 1.0),
        ("LONGSTICKY", _MID + "0" * 5000 + "1", _F1),
        ("LONGTIE", _MID + "0" * 5000, 1.0),
        ("LEADZERODEC", "0" * 5000 + "2", 2.0),
        # exponent bounded after the digit count, not before (jar: CLAMP)
        ("CLAMP", "0." + "0" * 150000 + "1e150001", 1.0),
        # exponent limit grows with the trailing zeros (jar: EXPLIMIT, review 3)
        ("EXPLIMIT", "1" + "0" * 1000 + "e-1000", 1.0),
        # long hex (jar: HEXCLAMP, HEXCLAMP2)
        ("HEXCLAMP", "0x0." + "0" * 30000 + "1p120000", 0.0625),
        ("HEXCLAMP2", "0x1" + "0" * 30000 + "p-119999", 2.0),
        # reviewer's agreeing probes
        ("HEXSTICKY", "0x1.0000010000000000000001p0", _F1),
        ("HEXTIE", "0x1.000001p0", 1.0),
        ("HEXTIE3", "0x1.000003p0", 1.0000002384185791015625),
        ("OVFBELOW", "3.4028235677973366e38", 3.4028234663852886e38),
        ("OVFMID", "3.40282356779733661637539395458142568448e38", math.inf),
        ("MINSUB", "1.4e-45", 1.401298464324817e-45),
        ("HALFSUB_UP", "7.006492321624086e-46", 1.401298464324817e-45),
        ("HALFSUB_DN", "7.0064923216240853546e-46", 0.0),
        ("DEC_SUBN", "1.1754942e-38", 1.1754942106924411e-38),
        ("EXPLEADZ", "1e0000000000000000000002", 100.0),
        ("EXPOVF", "1e99999999999", math.inf),
        ("PLUSHEX", "+0x1p1", 2.0),
        ("HEXNOINT", "0x.1p4", 1.0),
        ("SUFFIXD_HEX", "0x1p1D", 2.0),
        ("DOTONLYEXP", "1.e1", 10.0),
    ]


@pytest.mark.parametrize(("name", "token", "expected"), _jar_probes())
def test_jar_captured_tokens(name: str, token: str, expected: float) -> None:
    """Jar captures (see the block comment above); ``name`` is the probe's id."""
    assert parse_float32(token) == expected, name


@pytest.mark.parametrize("text", ["infinity", "nan"])
def test_lowercase_special_values_rejected_like_the_jar(text: str) -> None:
    """Jar captures: matrix tokens ``infinity`` and ``nan`` give LEGACY_FAILED."""
    with pytest.raises(ValueError):
        parse_float32(text)


def test_long_token_matrix_scores_like_the_jar() -> None:
    """Jar capture (LONGSTICKY): A / A <5000-digit token>, A vs A: SCORE=1.0000001."""
    matrix = parse_matrix("LONGSTICKY", f"A\nA {_MID + '0' * 5000 + '1'}\n")
    assert align("A", "A", matrix=matrix, gap_open=10.0, gap_extend=0.5).score == _F1


_SUBPROCESS_SCRIPT = """
from jaligner_py.io.javafloat import parse_float32
toks = [
    "1.000000059604644775390625" + "0" * 5000 + "1",
    "1." + "0" * 5000,
    "0." + "0" * 150000 + "1e150001",
    "0x0." + "0" * 30000 + "1p120000",
    "0x1" + "0" * 30000 + "p-119999",
]
print([repr(parse_float32(t)) for t in toks])
"""


def test_long_tokens_do_not_depend_on_the_int_digit_limit() -> None:
    """Identical results with PYTHONINTMAXSTRDIGITS unset and set to 0."""
    results = []
    for limit in (None, "0"):
        env = {k: v for k, v in os.environ.items() if k != "PYTHONINTMAXSTRDIGITS"}
        env["PYTHONPATH"] = str(Path(__file__).resolve().parents[3] / "src")
        if limit is not None:
            env["PYTHONINTMAXSTRDIGITS"] = limit
        run = subprocess.run(
            [sys.executable, "-c", _SUBPROCESS_SCRIPT],
            env=env,
            capture_output=True,
            text=True,
            check=True,
        )
        results.append(run.stdout)
    assert results[0] == results[1]
    assert results[0].strip() == "['1.0000001192092896', '1.0', '1.0', '0.0625', '2.0']"


def test_cli_penalty_accepts_a_long_token(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """Jar-captured semantics (LONGDEC5000 = 1.0) on the CLI penalty path."""
    fa, fb = tmp_path / "a.fasta", tmp_path / "b.fasta"
    fa.write_text(">a\nAC\n", encoding="utf-8")
    fb.write_text(">b\nAC\n", encoding="utf-8")
    assert main([str(fa), str(fb), "BLOSUM62", "1." + "0" * 5000, "0.5"]) == 0
    assert "Gap open: 1.0" in capsys.readouterr().out
