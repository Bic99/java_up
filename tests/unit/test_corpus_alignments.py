"""Full-alignment equivalence against the captured jar output.

The golden-master test checks scores. This also checks identity, gap count,
length and both aligned strings (JA-03: ties broken exactly like the original),
for every captured case except the declared deviations (ADR 0006, ADR 0008).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from jaligner_py import align_files

CORPUS = Path(__file__).resolve().parents[2] / "corpus"
DECLARED_DEVIATIONS = {"empty-a", "gapped-input"}


def _parse(text: str) -> dict[str, str]:
    return dict(line.split("=", 1) for line in text.splitlines() if "=" in line)


def _cases() -> list[pytest.ParameterSet]:
    out: list[pytest.ParameterSet] = []
    for case_dir in sorted(CORPUS.iterdir()):
        if case_dir.name in DECLARED_DEVIATIONS:
            continue
        for captured in sorted((case_dir / "expected").glob("jaligner-*.txt")):
            matrix, gap_open, gap_extend = captured.stem.split("-", 1)[1].rsplit("-", 2)
            out.append(
                pytest.param(
                    case_dir,
                    matrix,
                    float(gap_open),
                    float(gap_extend),
                    captured,
                    id=f"{case_dir.name}[{matrix}/{gap_open}/{gap_extend}]",
                )
            )
    return out


@pytest.mark.parametrize("case_dir,matrix,gap_open,gap_extend,captured", _cases())
def test_alignment_matches_captured(
    case_dir: Path, matrix: str, gap_open: float, gap_extend: float, captured: Path
) -> None:
    expected = _parse(captured.read_text(encoding="utf-8"))
    actual = align_files(
        case_dir / "a.fasta",
        case_dir / "b.fasta",
        matrix=matrix,
        gap_open=gap_open,
        gap_extend=gap_extend,
    )
    assert actual.score == float(expected["SCORE"])
    assert actual.identity == int(expected["IDENTITY"])
    assert actual.gaps == int(expected["GAPS"])
    assert actual.length == int(expected["LEN"])
    assert actual.aligned_a == expected["A1"]
    assert actual.aligned_b == expected["A2"]
