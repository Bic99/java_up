"""JA-01 and JA-02: scores from the Gherkin (captured from the legacy jar).

Every expected value below is quoted from ``docs/stories/alignment-core.md`` and
corresponds to a file in ``corpus/*/expected/``. None was calculated here.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from jaligner_py import Alignment, align, align_files

CORPUS = Path(__file__).resolve().parents[2] / "corpus"


def run(case: str, gap_open: float, gap_extend: float, matrix: str = "BLOSUM62") -> Alignment:
    return align_files(
        CORPUS / case / "a.fasta",
        CORPUS / case / "b.fasta",
        matrix=matrix,
        gap_open=gap_open,
        gap_extend=gap_extend,
    )


def test_identical_sequences() -> None:
    result = run("identical", 10.0, 0.5)
    assert result.score == 339.0
    assert result.identity == result.length == 60


@pytest.mark.parametrize(
    ("case", "score"),
    [("unrelated", 30.0), ("single-substitution", 334.0)],
)
def test_other_ja01_scores(case: str, score: float) -> None:
    assert run(case, 10.0, 0.5).score == score


def test_antibody_domains_at_two_penalty_sets() -> None:
    assert run("antibody-vh-vl", 10.0, 0.5).score == 100.5
    assert run("antibody-vh-vl", 12.0, 2.0).score == 80.0


@pytest.mark.parametrize(
    ("case", "gap_open", "gap_extend", "score"),
    [
        ("single-gap-1", 10.0, 0.5, 325.0),
        ("single-gap-1", 12.0, 2.0, 323.0),
        ("single-gap-2", 10.0, 0.5, 320.5),
        ("single-gap-2", 12.0, 2.0, 317.0),
        ("single-gap-3", 10.0, 0.5, 316.0),
        ("single-gap-3", 12.0, 2.0, 311.0),
        ("long-gap-20", 10.0, 0.5, 211.5),
        ("long-gap-20", 12.0, 2.0, 181.0),
    ],
)
def test_gap_cost_scales_with_length_minus_one(
    case: str, gap_open: float, gap_extend: float, score: float
) -> None:
    assert run(case, gap_open, gap_extend).score == score


def test_a_length_one_gap_is_charged_no_extend_penalty() -> None:
    """ADR 0002 guard: fails if anyone reinstates the Javadoc's open + L x extend."""
    assert run("single-gap-1", 10.0, 0.5).score == 325.0
    assert run("single-gap-1", 10.0, 1.0).score == 325.0


def test_raising_open_moves_a_length_one_gap_by_exactly_the_open_change() -> None:
    assert run("single-gap-1", 10.0, 0.5).score == 325.0
    assert run("single-gap-1", 12.0, 2.0).score == 323.0


def test_blosum50_scores_match_the_capture() -> None:
    expected = (CORPUS / "identical" / "expected" / "jaligner-BLOSUM50-10.0-0.5.txt").read_text()
    score = float(expected.splitlines()[0].split("=")[1])
    assert run("identical", 10.0, 0.5, matrix="BLOSUM50").score == score


def test_long_2000_pair_aligns() -> None:
    assert run("long-2000", 10.0, 0.5).score == 271.0
    assert run("long-2000", 12.0, 2.0).score == 50.0


def test_align_normalises_strings_like_the_original_parser() -> None:
    result = align(" wny TT\n", "WNYTT", matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    assert result.aligned_a == result.aligned_b == "WNYTT"
    assert result.score == 11.0 + 6.0 + 7.0 + 5.0 + 5.0


def test_penalties_are_required() -> None:
    with pytest.raises(TypeError):
        align("A", "A", matrix="BLOSUM62")  # type: ignore[call-arg]


def test_non_dyadic_penalties_round_like_a_java_float() -> None:
    # Captured from the jar (Drive, BLOSUM62, open 10.1, extend 0.3): SCORE=316.3,
    # which Java prints for the float 316.29998779296875. A double would give 316.3.
    result = run("single-gap-3", 10.1, 0.3)
    assert result.score == 316.29998779296875
    assert result.score != 316.3
