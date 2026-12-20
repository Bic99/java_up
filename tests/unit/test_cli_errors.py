"""CLI error contract (JA-01): ``--json`` failures are one JSON object on stdout."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from jaligner_py.cli import main


def _files(tmp_path: Path, a: str, b: str) -> tuple[str, str]:
    (tmp_path / "a.fasta").write_text(f">a\n{a}\n", encoding="utf-8")
    (tmp_path / "b.fasta").write_text(f">b\n{b}\n", encoding="utf-8")
    return str(tmp_path / "a.fasta"), str(tmp_path / "b.fasta")


def test_json_error_is_one_object_on_stdout_with_status_1(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fa, fb = _files(tmp_path, "AC-D", "ACDD")
    status = main(["--json", fa, fb, "BLOSUM62", "10.0", "0.5"])
    captured = capsys.readouterr()
    assert status == 1
    assert captured.err == ""
    payload = json.loads(captured.out)  # exactly one JSON document
    assert set(payload) == {"error", "message"}
    assert payload["error"] == "GapCharacterInInputError"
    assert "position 3" in payload["message"]
    assert captured.out.count("\n") == 1


def test_json_error_names_the_subclass_for_a_matrix_error(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fa, fb = _files(tmp_path, "ACD", "ACD")
    status = main(["--json", fa, fb, "NO_SUCH_MATRIX", "10.0", "0.5"])
    payload = json.loads(capsys.readouterr().out)
    assert status == 1
    assert payload["error"] == "MatrixError"
    assert "NO_SUCH_MATRIX" in payload["message"]


def test_without_json_the_error_goes_to_stderr(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    fa, fb = _files(tmp_path, "AC-D", "ACDD")
    status = main([fa, fb, "BLOSUM62", "10.0", "0.5"])
    captured = capsys.readouterr()
    assert status == 1
    assert captured.out == ""
    assert captured.err.startswith("error: ")
    assert "position 3" in captured.err
