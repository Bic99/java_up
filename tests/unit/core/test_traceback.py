"""JA-03: traceback precedence STOP > DIAGONAL > UP > LEFT (ADR 0003).

``choose_direction`` cases are constructed ties. The end-to-end cases were
captured by running the legacy jar (``jaligner.jar`` classes, via a
``SequenceParser.parse(String)`` / ``SmithWatermanGotoh.align`` driver).

Which ties each end-to-end case visits (recomputed with an instrumented copy of
the recurrence, ``build/review/ties.py``, on the cells the traceback walks):

* ``test_up_left_ties_match_the_jar``: every case visits an UP=LEFT tie, the
  only evidence against the original for "UP beats LEFT". The WACAWA case
  visits nothing else;
* the first parametrised group below mostly visits NO tie (only
  ``ACDEACDE``/``ACDDEACDE`` meets a DIAGONAL=LEFT tie). They pin the
  precedence-independent path, not tie-breaking;
* DIAGONAL=UP ties on the traceback path are covered by the corpus
  (``tests/unit/test_corpus_alignments.py``: antibody-vh-vl, single-gap-2).
"""

from __future__ import annotations

import pytest

from jaligner_py import align
from jaligner_py.core.traceback import Direction, choose_direction
from jaligner_py.io.matrices import parse_matrix

NEG_INF = float("-inf")


def test_direction_values_are_the_originals() -> None:
    assert [
        d.value for d in (Direction.STOP, Direction.LEFT, Direction.DIAGONAL, Direction.UP)
    ] == [
        0,
        1,
        2,
        3,
    ]


def test_diagonal_beats_a_tying_vertical_gap() -> None:
    assert choose_direction(5.0, f=5.0, g=5.0) is Direction.DIAGONAL


def test_vertical_gap_beats_a_tying_horizontal_gap() -> None:
    # v == g, f differs; the horizontal candidate h tied too, but is only reached by elimination.
    assert choose_direction(4.0, f=2.0, g=4.0) is Direction.UP


def test_horizontal_gap_is_chosen_when_nothing_else_matches() -> None:
    assert choose_direction(4.0, f=2.0, g=3.0) is Direction.LEFT
    assert choose_direction(4.0, f=2.0, g=NEG_INF) is Direction.LEFT


def test_a_zero_scoring_diagonal_at_a_zero_cell_stops() -> None:
    assert choose_direction(0.0, f=0.0, g=NEG_INF) is Direction.STOP
    assert choose_direction(0.0, f=0.0, g=0.0) is Direction.STOP


def test_zero_diagonal_terminates_the_alignment_end_to_end() -> None:
    """B:B scores 0, so the A:A match scores 3 on top of a zero diagonal.

    STOP is tested before DIAGONAL: the zero-scoring B/B pair is not part of the
    alignment. A port written from the recurrence alone would report ``BA/BA``.
    """
    matrix = parse_matrix("zero-diag", "A B\nA 3 0\nB 0 0\n")
    result = align("BA", "BA", matrix=matrix, gap_open=1.0, gap_extend=0.5)
    assert (result.aligned_a, result.aligned_b) == ("A", "A")
    assert (result.start_a, result.start_b) == (1, 1)
    assert result.score == 3.0


@pytest.mark.parametrize(
    ("a", "b", "matrix", "gap_open", "gap_extend", "score", "identity", "gaps", "a1", "a2"),
    [
        ("ACGTACGT", "ACGACGT", "IDENTITY", 1.0, 0.5, 6.0, 7, 1, "ACGTACGT", "ACG-ACGT"),
        ("AACCAACC", "ACAC", "IDENTITY", 1.0, 1.0, 2.0, 2, 0, "AC", "AC"),
        ("CCAACC", "CCCC", "MATCH", 2.0, 1.0, 2.0, 2, 0, "CC", "CC"),
        ("ACDEACDE", "ACDDEACDE", "BLOSUM62", 4.0, 1.0, 44.0, 8, 1, "AC-DEACDE", "ACDDEACDE"),
        ("GGACGG", "GGGG", "IDENTITY", 0.5, 0.5, 3.0, 4, 2, "GGACGG", "GG--GG"),
        ("AAGAA", "AAAA", "IDENTITY", 1.0, 0.0, 3.0, 4, 1, "AAGAA", "AA-AA"),
    ],
)
def test_alignments_match_the_jar(
    a: str,
    b: str,
    matrix: str,
    gap_open: float,
    gap_extend: float,
    score: float,
    identity: int,
    gaps: int,
    a1: str,
    a2: str,
) -> None:
    result = align(a, b, matrix=matrix, gap_open=gap_open, gap_extend=gap_extend)
    assert result.score == score
    assert result.identity == identity
    assert result.gaps == gaps
    assert (result.aligned_a, result.aligned_b) == (a1, a2)


@pytest.mark.parametrize(
    ("a", "b", "score", "identity", "gaps", "a1", "a2"),
    [
        ("WWAWCWC", "WCCW", 29.0, 3, 1, "WAWCW", "WC-CW"),  # UP=LEFT and DIAGONAL=LEFT
        ("WACAWA", "CWCACWC", 31.0, 4, 2, "W-ACAW", "WCAC-W"),  # UP=LEFT only
        ("AACCW", "WCCAACW", 26.0, 4, 1, "AACCW", "AA-CW"),  # UP=LEFT and DIAGONAL=UP
    ],
)
def test_up_left_ties_match_the_jar(
    a: str, b: str, score: float, identity: int, gaps: int, a1: str, a2: str
) -> None:
    """The traceback of each case visits an UP=LEFT tie; values captured from the jar.

    BLOSUM62, open 2.0, extend 1.0.
    """
    result = align(a, b, matrix="BLOSUM62", gap_open=2.0, gap_extend=1.0)
    assert result.score == score
    assert result.identity == identity
    assert result.gaps == gaps
    assert (result.aligned_a, result.aligned_b) == (a1, a2)
