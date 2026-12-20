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
INCOMPLETE              a required report was missing or unparseable
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import dataclass, asdict
from pathlib import Path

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


def verdict(
    java: AlignmentResult | None,
    port: AlignmentResult | None,
    emboss: AlignmentResult | None,
) -> tuple[str, str]:
    if java is None or port is None:
        return "INCOMPLETE", "missing the Java original or the port result"

    if not _close(java.score, port.score):
        return (
            "PORT_DIVERGES",
            f"port {port.score} vs original {java.score} "
            f"(delta {abs((port.score or 0) - (java.score or 0)):g})",
        )

    if emboss is None:
        return (
            "INCOMPLETE",
            "port matches the original, but there is no independent EMBOSS "
            "witness. Both may share a defect.",
        )

    if not _close(java.score, emboss.score):
        delta = abs((java.score or 0) - (emboss.score or 0))
        return (
            "IMPLEMENTATIONS_DIVERGE",
            f"JAligner {java.score} vs EMBOSS {emboss.score} (delta {delta:g}). "
            "Check the affine gap convention: a delta equal to the extend "
            "penalty on gap-containing cases is the classic signature. "
            "Raise an ADR; do not adjust the port to split the difference.",
        )

    return "AGREE", "all three implementations match"


def _read(path: Path | None, parser) -> tuple[AlignmentResult | None, str | None]:
    if path is None:
        return None, None
    if not path.exists():
        return None, f"{path} does not exist"
    try:
        return parser(path.read_text(encoding="utf-8", errors="replace")), None
    except (ParseError, json.JSONDecodeError, ValueError) as exc:
        return None, f"{path}: {exc}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--case", required=True, help="case id, for the report")
    ap.add_argument("--params", default="", help="e.g. BLOSUM62/10.0/0.5")
    ap.add_argument("--jaligner", type=Path, help="legacy jar output")
    ap.add_argument("--port", type=Path, help="jaligner_py JSON output")
    ap.add_argument("--emboss", type=Path, help="EMBOSS water srspair report")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    java, e1 = _read(args.jaligner, parse_jaligner)
    port, e2 = _read(args.port, parse_port)
    emboss, e3 = _read(args.emboss, parse_emboss)
    problems = [e for e in (e1, e2, e3) if e]

    v, reason = verdict(java, port, emboss)

    if args.json:
        print(
            json.dumps(
                {
                    "case": args.case,
                    "params": args.params,
                    "verdict": v,
                    "reason": reason,
                    "problems": problems,
                    "results": {
                        r.source: asdict(r) for r in (java, port, emboss) if r
                    },
                },
                indent=2,
            )
        )
    else:
        def fmt(r: AlignmentResult | None) -> str:
            return "—" if r is None or r.score is None else f"{r.score:g}"

        print(f"| {args.case} | {args.params} | {fmt(java)} | {fmt(port)} "
              f"| {fmt(emboss)} | {v} |")
        if reason and v != "AGREE":
            print(f"    -> {reason}", file=sys.stderr)
        for p in problems:
            print(f"    !! {p}", file=sys.stderr)

    return 0 if v == "AGREE" else 1


if __name__ == "__main__":
    raise SystemExit(main())
