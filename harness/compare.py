#!/usr/bin/env python3
"""Three-way comparison of alignment scores: JAligner, jaligner_py, EMBOSS water.

Parses each tool's report, normalises to a common AlignmentResult, and emits a
verdict per case. Agreement between the port and the original is NOT sufficient:
both may have inherited the same defect. EMBOSS is the independent witness.

Verdicts
--------
AGREE                   all available implementations match within tolerance
PORT_DIVERGES           jaligner_py disagrees with the Java original -> a defect
IMPLEMENTATIONS_DIVERGE Java and EMBOSS disagree -> a finding; raise an ADR
WITNESS_DEFECT_DOCUMENTED
                        EMBOSS water misreports the score of a length-1
                        alignment (ADR 0009). Keyed on the signature -- the
                        EMBOSS report says "# Length: 1" AND its score differs
                        from JAligner's -- never on the case name. Requires the
                        jar and port to agree AND the jar score to equal the
                        matrix-row oracle (max(0, best single substitution score
                        over every residue pair of a x b, from the legacy matrix
                        file). If the oracle disagrees or cannot be computed the
                        row is IMPLEMENTATIONS_DIVERGE, not documented.
DECLARED_DEVIATION      the case's meta.json carries a machine-readable
                        ``declared_deviation`` {"adr", "expected_error"} (ADR
                        0006 empty input, ADR 0008 gap characters) AND the
                        port's JSON is an error object
                        {"error": "<ExceptionClassName>", ...} naming exactly
                        that expected_error. Jar and EMBOSS results are not
                        compared: the original's behaviour on these inputs is
                        the deviation. Exit code 0. Anything else on such a
                        case is NOT this verdict: a different error, or a
                        successful score, is PORT_DIVERGES; missing, empty or
                        unparseable port output (a crash) is INCOMPLETE.
INCOMPLETE              a required report was missing or unparseable
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections.abc import Callable
from dataclasses import asdict, dataclass
from pathlib import Path

DEFAULT_MATRIX_DIR = (
    Path(__file__).resolve().parent.parent
    / "legacy" / "src" / "jaligner" / "matrix" / "matrices"
)

# Scores are floats in both tools; compare with a tolerance rather than ==.
TOLERANCE = 1e-6


@dataclass(frozen=True)
class AlignmentResult:
    source: str
    score: float | None
    identity: int | None = None
    similarity: int | None = None
    gaps: int | None = None
    length: int | None = None
    error: str | None = None  # exception class name, when the port reported an error


class ParseError(Exception):
    """A report existed but could not be understood. Never silently treated as zero."""


# --------------------------------------------------------------------------
# EMBOSS water, srspair format
# --------------------------------------------------------------------------

_EMBOSS_SCORE = re.compile(r"^#\s*Score:\s*([-\d.eE+]+)\s*$", re.MULTILINE)
_EMBOSS_COUNT = re.compile(
    r"^#\s*(Identity|Similarity|Gaps|Length):\s*(?:(\d+)/(\d+)|(\d+))", re.MULTILINE
)


def parse_emboss(text: str) -> AlignmentResult:
    m = _EMBOSS_SCORE.search(text)
    if m is None:
        raise ParseError("no '# Score:' line in EMBOSS srspair report")
    counts: dict[str, int] = {}
    for key, num, _den, plain in _EMBOSS_COUNT.findall(text):
        counts[key.lower()] = int(num or plain)
    return AlignmentResult(
        source="emboss_water",
        score=float(m.group(1)),
        identity=counts.get("identity"),
        similarity=counts.get("similarity"),
        gaps=counts.get("gaps"),
        length=counts.get("length"),
    )


# --------------------------------------------------------------------------
# JAligner legacy jar
#
# The exact stdout format is NOT assumed. Confirm it against the real jar and
# tighten this parser; a loose regex that happens to match the wrong number is
# worse than a parse failure.
# --------------------------------------------------------------------------

_JALIGNER_SCORE = re.compile(r"\bScore\b\s*[:=]\s*([-\d.eE+]+)", re.IGNORECASE)
_JALIGNER_IDENT = re.compile(r"\bIdentity\b\s*[:=]\s*(\d+)", re.IGNORECASE)
_JALIGNER_SIMIL = re.compile(r"\bSimilarity\b\s*[:=]\s*(\d+)", re.IGNORECASE)
_JALIGNER_GAPS = re.compile(r"\bGaps\b\s*[:=]\s*(\d+)", re.IGNORECASE)


def parse_jaligner(text: str) -> AlignmentResult:
    m = _JALIGNER_SCORE.search(text)
    if m is None:
        raise ParseError(
            "no score found in JAligner output. Confirm the jar's output format "
            "and tighten _JALIGNER_SCORE rather than broadening it."
        )
    def _opt(rx: re.Pattern[str]) -> int | None:
        mm = rx.search(text)
        return int(mm.group(1)) if mm else None

    return AlignmentResult(
        source="jaligner",
        score=float(m.group(1)),
        identity=_opt(_JALIGNER_IDENT),
        similarity=_opt(_JALIGNER_SIMIL),
        gaps=_opt(_JALIGNER_GAPS),
    )


def parse_port(text: str) -> AlignmentResult:
    """The Python port emits JSON. We control this format, so it is strict."""
    data = json.loads(text)
    if isinstance(data, dict) and "error" in data:
        # Port error contract: {"error": "<ExceptionClassName>", "message": "..."}
        return AlignmentResult(source="jaligner_py", score=None, error=str(data["error"]))
    try:
        return AlignmentResult(
            source="jaligner_py",
            score=float(data["score"]),
            identity=data.get("identity"),
            similarity=data.get("similarity"),
            gaps=data.get("gaps"),
            length=data.get("length"),
        )
    except KeyError as exc:
        raise ParseError(f"port JSON missing required key: {exc}") from exc


# --------------------------------------------------------------------------
# Verdict
# --------------------------------------------------------------------------


def _close(a: float | None, b: float | None) -> bool:
    return a is not None and b is not None and abs(a - b) <= TOLERANCE


# --------------------------------------------------------------------------
# Matrix-row oracle (ADR 0009)
# --------------------------------------------------------------------------


class OracleError(Exception):
    """The matrix-row oracle could not be computed (never treated as a pass)."""


def read_sequence(path: Path) -> str:
    """Read one FASTA record the way the corpus is written and the original reads it.

    Source: jaligner.util.SequenceParser.prepare -- header lines ('>') are
    dropped, whitespace removed, text upper-cased (ADR 0007/0008 keep this).
    """
    if not path.exists():
        raise OracleError(f"{path} does not exist")
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    body = "".join(ln for ln in lines if not ln.lstrip().startswith(">"))
    return "".join(body.split()).upper()


def load_matrix(
    name: str, matrix_dir: Path = DEFAULT_MATRIX_DIR
) -> dict[tuple[str, str], float]:
    """Parse a legacy JAligner matrix file (labelled square, '#' comments).

    Source: legacy/src/jaligner/matrix/matrices/<name>, read by
    jaligner.matrix.MatrixLoader. Values are taken verbatim from the file.
    """
    path = matrix_dir / name
    if not path.exists():
        raise OracleError(f"matrix file {path} does not exist")
    cols: list[str] | None = None
    table: dict[tuple[str, str], float] = {}
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if cols is None:
            cols = parts
            continue
        if len(parts) != len(cols) + 1:
            raise OracleError(f"{path}: malformed matrix row {line!r}")
        for col, val in zip(cols, parts[1:], strict=True):
            table[(parts[0], col)] = float(val)
    if not table:
        raise OracleError(f"{path}: no matrix rows found")
    return table


def oracle_score(a: str, b: str, matrix: dict[tuple[str, str], float]) -> float:
    """Best possible length-1 local alignment: max(0, max_{x in a, y in b} s(x, y)).

    Source: ADR 0009 (matrix-row oracle). A one-residue local alignment cannot
    beat the best single pair, and that pair is itself a valid alignment, so
    when the optimum has length 1 its score equals this value. The 0 floor is
    the Smith-Waterman empty alignment (ADR 0009 probe p6).
    """
    if not a or not b:
        raise OracleError("empty sequence: oracle undefined")
    best = 0.0
    for x in sorted(set(a)):
        for y in sorted(set(b)):
            try:
                best = max(best, matrix[(x, y)])
            except KeyError as exc:
                raise OracleError(f"residue pair {x}/{y} not in matrix") from exc
    return best


def compute_oracle(
    case_dir: Path, matrix_name: str, matrix_dir: Path = DEFAULT_MATRIX_DIR
) -> float:
    """Oracle score for a corpus case directory (a.fasta, b.fasta) and matrix name."""
    a = read_sequence(case_dir / "a.fasta")
    b = read_sequence(case_dir / "b.fasta")
    return oracle_score(a, b, load_matrix(matrix_name, matrix_dir))


def is_witness_defect_signature(
    java: AlignmentResult, emboss: AlignmentResult
) -> bool:
    """ADR 0009 signature: EMBOSS alignment Length is 1 and its score differs."""
    return emboss.length == 1 and not _close(java.score, emboss.score)


def load_declared_deviation(case_dir: Path | None) -> dict[str, str] | None:
    """Read ``declared_deviation`` from ``<case_dir>/meta.json``, if present.

    Returns ``{"adr": ..., "expected_error": ...}`` or None when the case
    declares nothing. A marker without a string ``expected_error`` raises
    ParseError: a malformed declaration must never silently disable the check.
    """
    if case_dir is None or not (case_dir / "meta.json").exists():
        return None
    try:
        meta = json.loads((case_dir / "meta.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ParseError(f"{case_dir / 'meta.json'}: {exc}") from exc
    dev = meta.get("declared_deviation") if isinstance(meta, dict) else None
    if dev is None:
        return None
    if not isinstance(dev, dict) or not isinstance(dev.get("expected_error"), str):
        raise ParseError(f"{case_dir / 'meta.json'}: declared_deviation needs expected_error")
    return {"adr": str(dev.get("adr", "")), "expected_error": dev["expected_error"]}


def _declared_verdict(
    port: AlignmentResult | None, declared: dict[str, str]
) -> tuple[str, str]:
    expected = declared["expected_error"]
    adr = declared["adr"]
    if port is None:
        return (
            "INCOMPLETE",
            f"ADR {adr} declares {expected}, but the port output is missing or "
            "unparseable (a crash looks like this)",
        )
    if port.error == expected:
        return "DECLARED_DEVIATION", f"ADR {adr}: port raised {expected}, as declared"
    if port.error is not None:
        return (
            "PORT_DIVERGES",
            f"ADR {adr} declares {expected}, but the port raised {port.error}",
        )
    return (
        "PORT_DIVERGES",
        f"ADR {adr} declares {expected}, but the port returned a score ({port.score})",
    )


def verdict(
    java: AlignmentResult | None,
    port: AlignmentResult | None,
    emboss: AlignmentResult | None,
    oracle: float | None = None,
    oracle_note: str | None = None,
    declared: dict[str, str] | None = None,
) -> tuple[str, str]:
    """Classify one row. ``oracle``/``oracle_note`` matter only for ADR 0009 rows.

    ``declared`` is the case's declared deviation (see load_declared_deviation);
    when given it alone decides the row.
    """
    if declared is not None:
        return _declared_verdict(port, declared)

    if port is not None and port.error is not None:
        return "PORT_DIVERGES", f"port raised {port.error} on a case that declares no deviation"

    if java is None or port is None:
        return "INCOMPLETE", "missing the Java original or the port result"

    if not _close(java.score, port.score):
        return (
            "PORT_DIVERGES",
            (f"port {port.score} vs original {java.score} "
            f"(delta {abs((port.score or 0) - (java.score or 0)):g})"),
        )

    if emboss is None:
        return (
            "INCOMPLETE",
            ("port matches the original, but there is no independent EMBOSS "
            "witness. Both may share a defect."),
        )

    if not _close(java.score, emboss.score):
        delta = abs((java.score or 0) - (emboss.score or 0))
        if is_witness_defect_signature(java, emboss):
            if oracle is None:
                return (
                    "IMPLEMENTATIONS_DIVERGE",
                    (f"JAligner {java.score} vs EMBOSS {emboss.score} on a length-1 "
                    "alignment (ADR 0009 signature), but the matrix-row oracle "
                    f"could not be computed ({oracle_note or 'no --case-dir given'}). "
                    "Not documented without a substitute witness."),
                )
            if not _close(java.score, oracle):
                return (
                    "IMPLEMENTATIONS_DIVERGE",
                    (f"ADR 0009 signature (EMBOSS Length 1) but the matrix-row "
                    f"oracle failed: oracle {oracle} vs JAligner {java.score} "
                    f"(EMBOSS {emboss.score}). The original is not vindicated."),
                )
            return (
                "WITNESS_DEFECT_DOCUMENTED",
                (f"ADR 0009: EMBOSS reports a length-1 alignment with score "
                f"{emboss.score}; JAligner {java.score} = port = matrix-row "
                f"oracle {oracle}."),
            )
        gap_counts = [g for g in (java.gaps, emboss.gaps) if g is not None]
        if any(g > 0 for g in gap_counts):
            hint = (
                "The alignment contains gaps. Check the affine gap convention: "
                "a delta equal to the extend penalty is the classic signature. "
            )
        elif gap_counts:
            hint = (
                "The alignment contains no gaps, so the gap convention is not "
                "the explanation. "
            )
        else:
            hint = "Gap count unavailable; do not assume the gap convention. "
        return (
            "IMPLEMENTATIONS_DIVERGE",
            f"JAligner {java.score} vs EMBOSS {emboss.score} (delta {delta:g}). "
            + hint
            + "Raise an ADR; do not adjust the port to split the difference.",
        )

    return "AGREE", "all three implementations match"


def _read(
    path: Path | None, parser: Callable[[str], AlignmentResult]
) -> tuple[AlignmentResult | None, str | None]:
    if path is None:
        return None, None
    if not path.exists():
        return None, f"{path} does not exist"
    try:
        return parser(path.read_text(encoding="utf-8", errors="replace")), None
    except (ParseError, json.JSONDecodeError, ValueError) as exc:
        return None, f"{path}: {exc}"


_PASSING = ("AGREE", "WITNESS_DEFECT_DOCUMENTED", "DECLARED_DEVIATION")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--case", required=True, help="case id, for the report")
    ap.add_argument("--params", default="", help="e.g. BLOSUM62/10.0/0.5")
    ap.add_argument("--jaligner", type=Path, help="legacy jar output")
    ap.add_argument("--port", type=Path, help="jaligner_py JSON output")
    ap.add_argument("--emboss", type=Path, help="EMBOSS water srspair report")
    ap.add_argument("--case-dir", type=Path,
                    help="corpus case dir (a.fasta, b.fasta); enables the ADR 0009 oracle")
    ap.add_argument("--matrix-dir", type=Path, default=DEFAULT_MATRIX_DIR,
                    help="legacy matrix directory (default: legacy/src/jaligner/matrix/matrices)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    java, e1 = _read(args.jaligner, parse_jaligner)
    port, e2 = _read(args.port, parse_port)
    emboss, e3 = _read(args.emboss, parse_emboss)
    problems = [e for e in (e1, e2, e3) if e]

    declared: dict[str, str] | None = None
    try:
        declared = load_declared_deviation(args.case_dir)
    except ParseError as exc:
        problems.append(str(exc))

    oracle: float | None = None
    oracle_note: str | None = None
    if (java is not None and emboss is not None
            and is_witness_defect_signature(java, emboss)):
        matrix_name = args.params.split("/")[0]
        if args.case_dir is None or not matrix_name:
            oracle_note = "need --case-dir and --params MATRIX/open/extend"
        else:
            try:
                oracle = compute_oracle(args.case_dir, matrix_name, args.matrix_dir)
            except OracleError as exc:
                oracle_note = str(exc)

    v, reason = verdict(java, port, emboss, oracle, oracle_note, declared)

    if args.json:
        print(
            json.dumps(
                {
                    "case": args.case,
                    "params": args.params,
                    "verdict": v,
                    "reason": reason,
                    "problems": problems,
                    "oracle": oracle,
                    "declared_deviation": declared,
                    "results": {
                        r.source: asdict(r) for r in (java, port, emboss) if r
                    },
                },
                indent=2,
            )
        )
    else:
        def fmt(r: AlignmentResult | None) -> str:
            if r is not None and r.error is not None:
                return r.error
            return "—" if r is None or r.score is None else f"{r.score:g}"

        print(f"| {args.case} | {args.params} | {fmt(java)} | {fmt(port)} "
              f"| {fmt(emboss)} | {v} |")
        if reason and v != "AGREE":
            print(f"    -> {reason}", file=sys.stderr)
        for p in problems:
            print(f"    !! {p}", file=sys.stderr)

    return 0 if v in _PASSING else 1


if __name__ == "__main__":
    # Windows consoles/pipes default to a legacy code page, which turns the
    # em dash in the report into '?'. Always emit UTF-8.
    for _stream in (sys.stdout, sys.stderr):
        _stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    raise SystemExit(main())
