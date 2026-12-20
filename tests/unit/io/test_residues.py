"""JA-06: parse sequences the way the original does (ADR 0007, 0010)."""

from __future__ import annotations

from pathlib import Path

import pytest

from jaligner_py import align, align_files
from jaligner_py.errors import UnknownResidueError
from jaligner_py.io.sequence import parse_sequence_text

CORPUS = Path(__file__).resolve().parents[3] / "corpus"


def test_lowercase_is_silently_uppercased() -> None:
    def score(case: str) -> float:
        d = CORPUS / case
        return align_files(
            d / "a.fasta", d / "b.fasta", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5
        ).score

    assert score("lowercase") == 339.0 == score("identical")


def test_whitespace_and_line_breaks_are_stripped() -> None:
    parsed = parse_sequence_text(">x desc\nAC D\n\tEF\r\nG H\n")
    assert parsed.residues == "ACDEFGH"
    assert parsed.name == "x"


@pytest.mark.parametrize("residue", ["X", "B", "Z", "U", "*"])
def test_whitelisted_residues_are_accepted(residue: str) -> None:
    result = align(
        "A" + residue + "C", "A" + residue + "C", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5
    )
    assert result.score > 0


@pytest.mark.parametrize("residue", ["J", "O"])
def test_j_and_o_are_rejected_naming_residue_position_and_matrix(residue: str) -> None:
    with pytest.raises(UnknownResidueError) as err:
        align("AC" + residue, "ACD", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    message = str(err.value)
    assert repr(residue) in message
    assert "position 3" in message
    assert "BLOSUM62" in message


def test_u_scores_zero_against_everything_including_itself() -> None:
    """ADR 0010: the original's zero-initialised float[127][127]."""
    # A:A=4, C:C=9; the U:U pair adds exactly 0.0 between them.
    assert align("AUC", "AUC", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5).score == 13.0
    assert align("U", "W", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5).score == 0.0
