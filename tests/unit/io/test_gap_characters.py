"""JA-05: gap characters in input are rejected (ADR 0008); '*' and U per ADR 0010."""

from __future__ import annotations

from pathlib import Path

import pytest

from jaligner_py import align, align_files
from jaligner_py.errors import GapCharacterInInputError
from jaligner_py.io.matrices import parse_matrix

CORPUS = Path(__file__).resolve().parents[3] / "corpus"


def test_original_scored_dash_as_free_and_above_the_real_deletion() -> None:
    gapped = (CORPUS / "gapped-input/expected/jaligner-BLOSUM62-10.0-0.5.txt").read_text()
    honest = (CORPUS / "single-gap-3/expected/jaligner-BLOSUM62-10.0-0.5.txt").read_text()
    assert gapped.startswith("SCORE=321.0")
    assert honest.startswith("SCORE=316.0")


def test_port_rejects_dash_with_position_and_advice() -> None:
    case = CORPUS / "gapped-input"
    with pytest.raises(GapCharacterInInputError) as err:
        align_files(
            case / "a.fasta", case / "b.fasta", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5
        )
    message = str(err.value)
    assert "position" in message
    assert "strip" in message
    assert "'-'" in message


def test_dash_position_is_one_based() -> None:
    with pytest.raises(GapCharacterInInputError, match="position 3"):
        align("AC-D", "ACDD", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)


def test_a_matrix_that_defines_dash_is_honoured() -> None:
    m = parse_matrix("dashy", "A -\nA 5 -2\n- -2 1\n")
    result = align("A-", "A-", matrix=m, gap_open=10.0, gap_extend=0.5)
    assert result.score == 6.0


def test_nonstandard_residues_xbzu_score_132_and_165() -> None:
    case = CORPUS / "nonstandard-residues"
    result = align_files(
        case / "a.fasta", case / "b.fasta", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5
    )
    assert result.score == 132.0
    result = align_files(
        case / "a.fasta", case / "b.fasta", matrix="BLOSUM50", gap_open=10.0, gap_extend=0.5
    )
    assert result.score == 165.0


def test_star_is_scored_from_the_matrix_adr_0008_example() -> None:
    """ADR 0008's own example; jar: SCORE=44.0, A1=ACD*FGHIK, A2=ACDEFGHIK.

    If ``*`` scored 0.0 instead of BLOSUM62's -4 the total would be 48.0.
    """
    result = align(
        "ACD*FGHIK", "ACDEFGHIKLMNPQRSTVWY", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5
    )
    assert result.score == 44.0
    assert (result.aligned_a, result.aligned_b) == ("ACD*FGHIK", "ACDEFGHIK")
