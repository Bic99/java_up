"""JA-02: affine gaps cost ``open + (L - 1) x extend`` (ADR 0002).

Expected values are quoted from ``docs/stories/alignment-core.md`` and match
``corpus/*/expected/`` (captured from the legacy jar).
"""

from __future__ import annotations

import pytest
from test_api import run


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
