"""Tests for harness/compare.py verdicts, incl. the ADR 0009 matrix-row oracle."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "harness"))
import compare

LONG = "WNYTTMVGYGHNSGRSVYEMTGPKIRLNWEISISEAAQWEHPRMVDRDKYTMWVYNRAGV"
FLT_MAX = "-340282346638528859811704183484516925440.0"


def emboss_report(score: str, length: int, gaps: int = 0) -> str:
    return (
        f"# Length: {length}\n# Identity:     1/{length} (100.0%)\n"
        f"# Similarity:   1/{length} (100.0%)\n# Gaps:         {gaps}/{length} (0.0%)\n"
        f"# Score: {score}\n"
    )


def jar_report(score: float, gaps: int = 0, length: int = 1) -> str:
    return f"SCORE={score}\nIDENTITY=1\nGAPS={gaps}\nLEN={length}\nA1=M\nA2=M\n"


def run(
    tmp_path: Path,
    *,
    a: str,
    b: str,
    jar: str,
    emboss: str,
    port_score: float | None,
    matrix: str = "BLOSUM62",
) -> dict[str, object]:
    case = tmp_path / "case"
    case.mkdir()
    (case / "a.fasta").write_text(f">a\n{a}\n", encoding="utf-8")
    (case / "b.fasta").write_text(f">b\n{b}\n", encoding="utf-8")
    (tmp_path / "j.txt").write_text(jar, encoding="utf-8")
    (tmp_path / "e.water").write_text(emboss, encoding="utf-8")
    args = [
        "--case", "t", "--params", f"{matrix}/10.0/0.5", "--json",
        "--jaligner", str(tmp_path / "j.txt"),
        "--emboss", str(tmp_path / "e.water"),
        "--case-dir", str(case),
    ]
    if port_score is not None:
        (tmp_path / "p.json").write_text(json.dumps({"score": port_score}), encoding="utf-8")
        args += ["--port", str(tmp_path / "p.json")]
    return {"args": args}


def verdict_of(capsys: pytest.CaptureFixture[str], spec: dict[str, object]) -> dict[str, object]:
    args = spec["args"]
    assert isinstance(args, list)
    compare.main(args)
    out: dict[str, object] = json.loads(capsys.readouterr().out)
    return out


def test_single_residue_signature_is_documented(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a="M", b=LONG, jar=jar_report(5.0), emboss=emboss_report(FLT_MAX, 1), port_score=5.0)
    out = verdict_of(capsys, spec)
    assert out["verdict"] == "WITNESS_DEFECT_DOCUMENTED"
    assert out["oracle"] == 5.0


def test_signature_row_documented_returns_zero(tmp_path: Path) -> None:
    spec = run(tmp_path, a="M", b="M", jar=jar_report(5.0), emboss=emboss_report(FLT_MAX, 1), port_score=5.0)
    args = spec["args"]
    assert isinstance(args, list)
    assert compare.main(args) == 0


def test_signature_row_blosum50(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a="M", b=LONG, jar=jar_report(7.0), emboss=emboss_report(FLT_MAX, 1),
               port_score=7.0, matrix="BLOSUM50")
    assert verdict_of(capsys, spec)["verdict"] == "WITNESS_DEFECT_DOCUMENTED"


def test_signature_row_port_disagrees(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a="M", b=LONG, jar=jar_report(5.0), emboss=emboss_report(FLT_MAX, 1), port_score=4.0)
    assert verdict_of(capsys, spec)["verdict"] == "PORT_DIVERGES"


def test_signature_row_port_missing(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a="M", b=LONG, jar=jar_report(5.0), emboss=emboss_report(FLT_MAX, 1), port_score=None)
    assert verdict_of(capsys, spec)["verdict"] == "INCOMPLETE"


def test_oracle_disagrees(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # Jar claims 6.0 for M vs LONG; the matrix says the best pair is 5.0.
    spec = run(tmp_path, a="M", b=LONG, jar=jar_report(6.0), emboss=emboss_report(FLT_MAX, 1), port_score=6.0)
    out = verdict_of(capsys, spec)
    assert out["verdict"] == "IMPLEMENTATIONS_DIVERGE"
    assert "oracle failed" in str(out["reason"])


def test_oracle_unavailable_is_not_documented(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a="M", b=LONG, jar=jar_report(5.0), emboss=emboss_report(FLT_MAX, 1),
               port_score=5.0, matrix="NOSUCHMATRIX")
    assert verdict_of(capsys, spec)["verdict"] == "IMPLEMENTATIONS_DIVERGE"


def test_mc_vs_long_probe_plausible_wrong_score(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    # ADR 0009 probe p7: EMBOSS prints M/M (Length 1) but scores it 4.0.
    spec = run(tmp_path, a="MC", b=LONG, jar=jar_report(5.0), emboss=emboss_report("4.0", 1), port_score=5.0)
    out = verdict_of(capsys, spec)
    assert out["verdict"] == "WITNESS_DEFECT_DOCUMENTED"
    assert out["oracle"] == 5.0


def test_p6_no_positive_partner_oracle_floor_zero(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a="C", b=LONG, jar=jar_report(0.0, length=0), emboss=emboss_report(FLT_MAX, 1), port_score=0.0)
    assert verdict_of(capsys, spec)["verdict"] == "WITNESS_DEFECT_DOCUMENTED"


def test_lowercase_input_is_uppercased_for_oracle(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a="m", b=LONG.lower(), jar=jar_report(5.0), emboss=emboss_report(FLT_MAX, 1), port_score=5.0)
    assert verdict_of(capsys, spec)["verdict"] == "WITNESS_DEFECT_DOCUMENTED"


def test_ordinary_agreeing_case(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a=LONG, b=LONG, jar=jar_report(300.0, length=60),
               emboss=emboss_report("300.0", 60), port_score=300.0)
    assert verdict_of(capsys, spec)["verdict"] == "AGREE"


def test_length_gt1_divergence_stays_diverge_with_gap_hint(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a=LONG, b=LONG, jar=jar_report(100.0, gaps=1, length=60),
               emboss=emboss_report("99.5", 60, gaps=1), port_score=100.0)
    out = verdict_of(capsys, spec)
    assert out["verdict"] == "IMPLEMENTATIONS_DIVERGE"
    assert "affine gap convention" in str(out["reason"])


def test_gapless_divergence_does_not_suggest_gap_convention(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    spec = run(tmp_path, a=LONG, b=LONG, jar=jar_report(100.0, gaps=0, length=60),
               emboss=emboss_report("99.0", 60, gaps=0), port_score=100.0)
    out = verdict_of(capsys, spec)
    assert out["verdict"] == "IMPLEMENTATIONS_DIVERGE"
    assert "affine gap convention" not in str(out["reason"])
    assert "no gaps" in str(out["reason"])


def test_oracle_matches_probe_build_files_if_present() -> None:
    root = Path(__file__).resolve().parents[2] / "build" / "adr0009" / "p7-MC-vs-long"
    if not (root / "a.fasta").exists():
        pytest.skip("build/adr0009 not generated")
    assert compare.compute_oracle(root, "BLOSUM62") == 5.0


def test_matrix_parser_reads_legacy_values() -> None:
    m = compare.load_matrix("BLOSUM62")
    assert m[("M", "M")] == 5.0
    assert compare.load_matrix("BLOSUM50")[("M", "M")] == 7.0
