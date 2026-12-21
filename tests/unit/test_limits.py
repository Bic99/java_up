"""JA-08: long sequences, the working size (ADR 0005) and the cap (ADR 0012).

ADR 0012 (Q-07) sets the maximum at 5,000 prepared residues per sequence:
longer raises ``SequenceTooLongError``, exactly 5,000 is accepted. Tests never
align 5,000 x 5,000 (too slow); 5,000 against a short sequence shows acceptance.
"""

from __future__ import annotations

import json
import random
import time
from pathlib import Path

import pytest
from test_api import run

from jaligner_py import MAX_SEQUENCE_LENGTH, align
from jaligner_py.cli import main
from jaligner_py.errors import SequenceError, SequenceTooLongError

SHORT = "ACDEFGHIKLMNPQRSTVWY" * 3


def test_a_2000_residue_pair_aligns() -> None:
    assert run("long-2000", 10.0, 0.5).score == 271.0
    assert run("long-2000", 12.0, 2.0).score == 50.0


def test_realistic_working_size_is_well_under_a_second() -> None:
    rng = random.Random(20261219)
    residues = "ACDEFGHIKLMNPQRSTVWY"
    a = "".join(rng.choice(residues) for _ in range(120))
    b = "".join(rng.choice(residues) for _ in range(120))
    start = time.perf_counter()
    result = align(a, b, matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    elapsed = time.perf_counter() - start
    assert result.score > 0
    assert elapsed < 0.5, f"120x120 took {elapsed:.3f}s"


def _align(a: str, b: str) -> None:
    align(a, b, matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)


def test_cap_is_5000() -> None:
    assert MAX_SEQUENCE_LENGTH == 5000


def test_error_is_a_sequence_error() -> None:
    assert issubclass(SequenceTooLongError, SequenceError)


def test_sequence_a_over_the_cap_raises() -> None:
    with pytest.raises(SequenceTooLongError) as info:
        _align("A" * 5001, SHORT)
    message = str(info.value)
    assert "sequence A" in message
    assert "5000" in message
    assert "5001" in message
    assert str(len(SHORT)) in message


def test_sequence_b_over_the_cap_raises() -> None:
    with pytest.raises(SequenceTooLongError) as info:
        _align(SHORT, "A" * 5001)
    message = str(info.value)
    assert "sequence B" in message
    assert "5000" in message
    assert "5001" in message
    assert str(len(SHORT)) in message


def test_exactly_5000_residues_is_accepted_and_fast() -> None:
    start = time.perf_counter()
    result = align("W" * 5000, "WWW", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    elapsed = time.perf_counter() - start
    assert result.score == 33.0
    assert elapsed < 5.0, f"5000x3 took {elapsed:.3f}s"


def test_whitespace_does_not_count_toward_length() -> None:
    padded = "W" * 2500 + " \n\t " + "W" * 2500 + "\n" * 10
    assert len(padded) > 5000
    result = align(padded, "WWW", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    assert result.score == 33.0


def test_align_files_enforces_the_cap(tmp_path: Path) -> None:
    from jaligner_py import align_files

    big = tmp_path / "big.fasta"
    big.write_text(">big\n" + "A" * 5001 + "\n")
    small = tmp_path / "small.fasta"
    small.write_text(">small\n" + SHORT + "\n")
    with pytest.raises(SequenceTooLongError):
        align_files(big, small, matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)


def test_cli_json_reports_the_error(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    big = tmp_path / "big.fasta"
    big.write_text(">big\n" + "A" * 5001 + "\n")
    small = tmp_path / "small.fasta"
    small.write_text(">small\n" + SHORT + "\n")
    status = main(["--json", str(big), str(small), "BLOSUM62", "10", "0.5"])
    assert status == 1
    out = json.loads(capsys.readouterr().out)
    assert out["error"] == "SequenceTooLongError"
    assert "5001" in out["message"]
    assert "5000" in out["message"]
