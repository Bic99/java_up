"""JA-04: degenerate input fails loudly (ADR 0006, declared deviation)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jaligner_py import align, align_files
from jaligner_py.cli import main
from jaligner_py.errors import EmptySequenceError, JAlignerError, SequenceError

CORPUS = Path(__file__).resolve().parents[3] / "corpus"
PARAMS = [
    ("BLOSUM62", 10.0, 0.5),
    ("BLOSUM62", 10.0, 1.0),
    ("BLOSUM62", 12.0, 2.0),
    ("BLOSUM50", 10.0, 0.5),
]


def test_the_original_returned_minus_infinity() -> None:
    for matrix, gap_open, gap_extend in PARAMS:
        captured = (
            CORPUS / "empty-a" / "expected" / f"jaligner-{matrix}-{gap_open}-{gap_extend}.txt"
        )
        assert captured.read_text(encoding="utf-8").startswith("SCORE=-Infinity")


@pytest.mark.parametrize(("matrix", "gap_open", "gap_extend"), PARAMS)
def test_empty_a_raises_naming_the_sequence_and_the_file(
    matrix: str, gap_open: float, gap_extend: float
) -> None:
    case = CORPUS / "empty-a"
    with pytest.raises(EmptySequenceError) as err:
        align_files(
            case / "a.fasta",
            case / "b.fasta",
            matrix=matrix,
            gap_open=gap_open,
            gap_extend=gap_extend,
        )
    message = str(err.value)
    assert "sequence A" in message
    assert str(case / "a.fasta") in message


def test_empty_b_names_sequence_b(tmp_path: Path) -> None:
    empty = tmp_path / "b.fasta"
    empty.write_text(">b\n\n", encoding="utf-8")
    with pytest.raises(EmptySequenceError) as err:
        align_files(
            CORPUS / "identical" / "a.fasta",
            empty,
            matrix="BLOSUM62",
            gap_open=10.0,
            gap_extend=0.5,
        )
    assert "sequence B" in str(err.value)
    assert str(empty) in str(err.value)


@pytest.mark.parametrize("content", ["", "\n", ">only a header\n", ">h\n   \n \t \n", "   "])
def test_empty_or_whitespace_only_records_raise(tmp_path: Path, content: str) -> None:
    f = tmp_path / "a.fasta"
    f.write_text(content, encoding="utf-8")
    with pytest.raises(EmptySequenceError):
        align_files(f, f, matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)


def test_empty_sequence_error_is_a_value_error_and_a_jaligner_error() -> None:
    assert issubclass(EmptySequenceError, ValueError)
    assert issubclass(EmptySequenceError, SequenceError)
    assert issubclass(EmptySequenceError, JAlignerError)


def test_align_rejects_an_empty_string() -> None:
    with pytest.raises(EmptySequenceError):
        align("", "ACD", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    with pytest.raises(EmptySequenceError):
        align("ACD", "  \n", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)


def test_a_single_residue_is_not_degenerate() -> None:
    case = CORPUS / "single-residue"
    result = align_files(
        case / "a.fasta", case / "b.fasta", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5
    )
    assert result.score == 5.0


def test_cli_reports_the_error_and_exits_nonzero(capsys: pytest.CaptureFixture[str]) -> None:
    case = CORPUS / "empty-a"
    code = main(["--json", str(case / "a.fasta"), str(case / "b.fasta"), "BLOSUM62", "10.0", "0.5"])
    captured = capsys.readouterr()
    assert code == 1
    assert captured.err == ""
    payload = json.loads(captured.out)  # --json error contract (JA-01)
    assert payload["error"] == "EmptySequenceError"
    assert "sequence A is empty" in payload["message"]
