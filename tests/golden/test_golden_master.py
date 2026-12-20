"""Golden-master tests: the port must reproduce the legacy jar's numbers.

These tests are generated from the captured corpus, not hand-written. An
expected value is NEVER edited to make a test pass; a mismatch is either a
defect in the port or a finding to escalate.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
CORPUS = REPO / "corpus"
TOLERANCE = 1e-6


def _cases() -> list[pytest.ParameterSet]:
    """Discover (case, params, expected) triples from the captured corpus."""
    out: list[pytest.ParameterSet] = []
    if not CORPUS.exists():
        return out
    for case_dir in sorted(CORPUS.iterdir()):
        expected_dir = case_dir / "expected"
        if not expected_dir.is_dir():
            continue
        for captured in sorted(expected_dir.glob("jaligner-*.txt")):
            # jaligner-BLOSUM62-10.0-0.5.txt -> ("BLOSUM62", "10.0", "0.5")
            matrix, gapopen, gapextend = captured.stem.split("-", 1)[1].rsplit("-", 2)
            out.append(
                pytest.param(
                    case_dir,
                    matrix,
                    float(gapopen),
                    float(gapextend),
                    captured,
                    id=f"{case_dir.name}[{matrix}/{gapopen}/{gapextend}]",
                )
            )
    return out


CASES = _cases()


@pytest.mark.skipif(not CASES, reason="corpus not yet captured — run the harness")
@pytest.mark.parametrize("case_dir,matrix,gapopen,gapextend,captured", CASES)
def test_port_reproduces_legacy_score(
    case_dir: Path,
    matrix: str,
    gapopen: float,
    gapextend: float,
    captured: Path,
) -> None:
    from jaligner_py import align_files  # noqa: PLC0415  (import inside test is deliberate)

    import sys

    sys.path.insert(0, str(REPO / "harness"))
    from compare import parse_jaligner  # type: ignore[import-not-found]

    expected = parse_jaligner(captured.read_text(encoding="utf-8"))
    actual = align_files(
        case_dir / "a.fasta",
        case_dir / "b.fasta",
        matrix=matrix,
        gap_open=gapopen,
        gap_extend=gapextend,
    )

    assert expected.score is not None, f"unparseable golden master: {captured}"
    assert actual.score == pytest.approx(expected.score, abs=TOLERANCE), (
        f"{case_dir.name} at {matrix}/{gapopen}/{gapextend}: "
        f"port scored {actual.score}, legacy jar scored {expected.score}. "
        f"Do not edit {captured} — fix the port, or escalate as an ADR."
    )


@pytest.mark.skipif(not CASES, reason="corpus not yet captured — run the harness")
def test_corpus_covers_the_gap_convention_discriminators() -> None:
    """Single-gap cases are what distinguish affine gap conventions.

    Without them the suite can pass while the port silently uses the wrong
    convention on every real alignment.
    """
    names = {p.values[0].name for p in CASES}  # type: ignore[union-attr]
    required = {"single-gap-1", "single-gap-2", "single-gap-3"}
    missing = required - names
    assert not missing, f"corpus is missing gap discriminators: {sorted(missing)}"


@pytest.mark.skipif(
    not (REPO / "docs" / "cross-check-report.md").exists(),
    reason="cross-check not yet run",
)
def test_no_unexplained_port_divergence() -> None:
    """PORT_DIVERGES is always a defect. It never ships."""
    report = (REPO / "docs" / "cross-check-report.md").read_text(encoding="utf-8")
    offenders = [ln for ln in report.splitlines() if "| PORT_DIVERGES |" in ln]
    assert not offenders, "port diverges from the original:\n" + "\n".join(offenders)
