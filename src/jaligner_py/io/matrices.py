"""Scoring matrix loading.

Ported from ``jaligner.matrix.MatrixLoader.load(String)`` and
``load(NamedInputStream)``, with the UI dependency removed (ADR 0001) and the
dense ``float[127][127]`` replaced by a sparse mapping (ADR 0004).

Tolerances of the original, preserved deliberately (ADR 0004):

* leading lines whose first non-blank character is ``#`` are comments; the
  comment skip happens only before the header line;
* tokens are separated by any run of ``" \\t\\r\\n\\f"``, so column spacing is free;
* only the first character of each header token and of each row label is used;
* a row may carry more tokens than the header has columns (extras are ignored);
* matrices may be asymmetric: ``scores[a][b]`` and ``scores[b][a]`` are stored
  independently;
* numbers are read like ``Float.parseFloat``: surrounding blanks, an optional
  ``f``/``F``/``d``/``D`` suffix, ``NaN`` and ``Infinity`` are accepted. Hex
  floats are not supported (never used by a bundled matrix).

Failures that the original reports as ``MatrixLoaderException`` (a blank line
inside the data, a row with too few numbers, an unreadable file) raise
``MatrixError``. A name containing a path separator is a file path; any other
name is a bundled matrix, exactly as in the original.
"""

from __future__ import annotations

import os
import re
from importlib import resources
from pathlib import Path

from jaligner_py.core.scoring import ScoringMatrix, to_float32
from jaligner_py.errors import MatrixError

_DELIMS = " \t\r\n\f"
_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_JAVA_FLOAT = re.compile(r"^[+-]?(?:NaN|Infinity|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?[fFdD]?)$")


def _tokens(line: str) -> list[str]:
    """Split like ``java.util.StringTokenizer`` with its default delimiters."""
    return [t for t in re.split(f"[{re.escape(_DELIMS)}]+", line) if t]


def _parse_float(token: str) -> float:
    """Ported from ``Float.parseFloat`` for the forms a matrix file can hold."""
    if not _JAVA_FLOAT.match(token):
        raise MatrixError(f"invalid score {token!r}")
    body = token[:-1] if token[-1] in "fFdD" else token
    if body.lstrip("+-") == "NaN":
        return float("nan")
    if body.lstrip("+-") == "Infinity":
        return float("-inf") if body.startswith("-") else float("inf")
    return to_float32(float(body))


def parse_matrix(name: str, text: str) -> ScoringMatrix:
    """Parse matrix file text.

    Ported from ``MatrixLoader.load(NamedInputStream)``.
    """
    lines = _LINE_BREAK.split(text)
    if lines and lines[-1] == "":
        lines.pop()  # BufferedReader.readLine() never yields a trailing empty line

    pos = 0
    # "Skip the comment lines". Java: line.trim().charAt(0) throws on a blank line.
    while pos < len(lines):
        stripped = lines[pos].strip(_DELIMS)
        if not stripped:
            raise MatrixError(f"matrix {name!r}: blank line before the header (line {pos + 1})")
        if stripped[0] != "#":
            break
        pos += 1
    if pos >= len(lines):
        raise MatrixError(f"matrix {name!r}: no header line")

    acids = [tok[0] for tok in _tokens(lines[pos])]
    pos += 1

    scores: dict[tuple[str, str], float] = {}
    for lineno in range(pos, len(lines)):
        tokens = _tokens(lines[lineno])
        if not tokens:
            raise MatrixError(f"matrix {name!r}: blank line in data (line {lineno + 1})")
        row = tokens[0][0]
        values = tokens[1:]
        if len(values) < len(acids):
            raise MatrixError(
                f"matrix {name!r}: row {row!r} (line {lineno + 1}) has {len(values)} "
                f"scores, header has {len(acids)} columns"
            )
        for col, token in zip(acids, values, strict=False):
            try:
                scores[(row, col)] = _parse_float(token)
            except MatrixError as exc:
                raise MatrixError(f"matrix {name!r}, line {lineno + 1}: {exc}") from None
    return ScoringMatrix(name=name, scores=scores)


def load_matrix(matrix: str) -> ScoringMatrix:
    """Load a bundled matrix by name, or a matrix file by path.

    Ported from ``MatrixLoader.load(String)``.
    """
    if os.sep in matrix or "/" in matrix:
        try:
            text = Path(matrix).read_text(encoding="utf-8")
        except OSError as exc:
            raise MatrixError(f"Failed opening input stream: {exc}") from exc
    else:
        resource = resources.files("jaligner_py").joinpath("matrices", matrix)
        if not resource.is_file():
            raise MatrixError(f"unknown bundled matrix {matrix!r}")
        text = resource.read_bytes().decode("utf-8")
    return parse_matrix(matrix, text)
