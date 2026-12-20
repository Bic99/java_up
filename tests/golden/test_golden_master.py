"""Golden-master tests: the port must reproduce the legacy jar's numbers.

These tests are generated from the captured corpus, not hand-written. An
expected value is NEVER edited to make a test pass; a mismatch is either a
defect in the port or a finding to escalate.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from compare import parse_jaligner

from jaligner_py import align_files, errors

REPO = Path(__file__).resolve().parents[2]
CORPUS = REPO / "corpus"
TOLERANCE = 1e-6


def _meta(case_dir: Path) -> dict[str, Any]:
    meta: dict[str, Any] = json.loads((case_dir / "meta.json").read_text(encoding="utf-8"))
    return meta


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


@pytest.mark.skipif(not CASES, reason="corpus not yet captured -- run the harness")
@pytest.mark.parametrize("case_dir,matrix,gapopen,gapextend,captured", CASES)
def test_port_reproduces_legacy_score(
    case_dir: Path,
    matrix: str,
    gapopen: float,
    gapextend: float,
    captured: Path,
) -> None:
    """Score equality with the jar, or the declared exception for declared deviations.

    A case whose meta.json carries ``declared_deviation`` (ADR 0006, ADR 0008)
    is not skipped: the port must raise exactly the declared exception.
    """
    declared = _meta(case_dir).get("declared_deviation")
    if declared is not None:
        expected_error = getattr(errors, declared["expected_error"])
        with pytest.raises(expected_error) as excinfo:
            align_files(
                case_dir / "a.fasta",
                case_dir / "b.fasta",
                matrix=matrix,
                gap_open=gapopen,
                gap_extend=gapextend,
            )
        assert type(excinfo.value) is expected_error
        return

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
        f"Do not edit {captured} -- fix the port, or escalate as an ADR."
    )


def _no_legacy_cases() -> list[pytest.ParameterSet]:
    """Cases the original rejects (ADR 0007): no captured score exists."""
    out: list[pytest.ParameterSet] = []
    for case_dir in sorted(CORPUS.iterdir()):
        meta_path = case_dir / "meta.json"
        if not meta_path.exists():
            continue
        spec = _meta(case_dir).get("no_legacy_reference")
        if spec is None:
            continue
        for matrix in spec["matrices"]:
            out.append(
                pytest.param(case_dir, matrix, spec["port_expected_error"],
                             id=f"{case_dir.name}[{matrix}]")
            )
    return out


@pytest.mark.parametrize("case_dir,matrix,error_name", _no_legacy_cases())
def test_no_legacy_reference_cases_follow_the_port_specification(
    case_dir: Path, matrix: str, error_name: str
) -> None:
    """J and O: the jar refuses them, so only the port's specified rule applies.

    ADR 0007: rejected unless the loaded matrix defines them. BLOSUM62/BLOSUM50
    do not, so the port raises UnknownResidueError. There is no jar number to
    compare; this is the port tested against its own specification.
    """
    assert not (case_dir / "expected").exists(), "a no-legacy case must have no capture"
    with pytest.raises(getattr(errors, error_name)):
        align_files(case_dir / "a.fasta", case_dir / "b.fasta", matrix=matrix,
                    gap_open=10.0, gap_extend=0.5)


@pytest.mark.skipif(not CASES, reason="corpus not yet captured -- run the harness")
def test_length_one_gap_costs_open_only_adr_0002_guard() -> None:
    """ADR 0002 guard: a length-1 gap ignores the extend penalty.

    single-gap-1 scores 325.0 at extend 0.5 and at extend 1.0 (both captured
    from the jar; the open penalty is 10.0 in both). The port must agree.
    """
    case = CORPUS / "single-gap-1"
    captured = {
        ext: parse_jaligner(
            (case / "expected" / f"jaligner-BLOSUM62-10.0-{ext}.txt").read_text(encoding="utf-8")
        ).score
        for ext in ("0.5", "1.0")
    }
    assert captured["0.5"] == captured["1.0"] == 325.0
    for ext in (0.5, 1.0):
        result = align_files(case / "a.fasta", case / "b.fasta", matrix="BLOSUM62",
                             gap_open=10.0, gap_extend=ext)
        assert result.score == pytest.approx(325.0, abs=TOLERANCE)


def test_declared_deviations_are_machine_readable() -> None:
    """ADR 0006 / ADR 0008 deviations are marked in meta.json, not only in prose."""
    assert _meta(CORPUS / "empty-a")["declared_deviation"]["expected_error"] == "EmptySequenceError"
    assert (
        _meta(CORPUS / "gapped-input")["declared_deviation"]["expected_error"]
        == "GapCharacterInInputError"
    )


@pytest.mark.skipif(not CASES, reason="corpus not yet captured -- run the harness")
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
