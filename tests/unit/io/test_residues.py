"""JA-06: parse sequences the way the original does (ADR 0007, 0010)."""

from __future__ import annotations

from pathlib import Path

import pytest

from jaligner_py import align, align_files
from jaligner_py.errors import UnknownResidueError
from jaligner_py.io.matrices import parse_matrix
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


@pytest.mark.parametrize(
    ("residue", "score"),
    [("X", 12.0), ("*", 14.0), ("B", 17.0), ("Z", 17.0)],
)
def test_whitelisted_residues_are_scored_from_the_matrix(residue: str, score: float) -> None:
    """Exact jar values (BLOSUM62, 10/0.5), e.g. AXC/AXC = 4 - 1 + 9 = 12.0.

    A silent 0.0 default would give 13.0 for X and 13.0 for '*' (4 + 0 + 9).
    """
    seq = "A" + residue + "C"
    result = align(seq, seq, matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    assert result.score == score
    assert (result.aligned_a, result.aligned_b) == (seq, seq)


def test_a_matrix_defining_j_and_o_accepts_them_and_scores_from_it() -> None:
    """ADR 0007: acceptance half. There is NO jar reference: the jar rejects J and O.

    The expected value is derived from the matrix written here, not captured:
    A:A 4, J:J 6, O:O 7, so AJOA against itself scores 4 + 6 + 7 + 4 = 21.0.
    """
    matrix = parse_matrix(
        "JO",
        "A J O\nA 4 -1 -2\nJ -1 6 -3\nO -2 -3 7\n",
    )
    result = align("AJOA", "AJOA", matrix=matrix, gap_open=10.0, gap_extend=0.5)
    assert result.score == 21.0
    assert (result.aligned_a, result.aligned_b) == ("AJOA", "AJOA")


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
