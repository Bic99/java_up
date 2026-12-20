"""FASTA and plain-sequence reading.

Ported from ``jaligner.util.SequenceParser.parse(File)``, ``parse(String)`` and
``prepare()``.

What the original tolerates, and the port keeps:

* a file is FASTA when its first line starts with ``>``; anything else is a
  plain sequence and the first line is data;
* only the first line may be a header: every later line goes through
  ``prepare()``, so a second ``>`` header line is a data line holding an
  invalid character, not a new record;
* each line is trimmed, upper-cased (case information is discarded, Q-05) and
  stripped of tabs, spaces, CR and LF;
* the FASTA name is the first blank-delimited word of the header, reduced to its
  last ``|``-separated token; the description is the rest.

What differs: the original validated characters against a fixed whitelist
here. The port validates against the loaded scoring matrix instead (ADR 0004,
0007, 0008); that step is separate from reading and lives with the alignment
entry points.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from jaligner_py.errors import EmptySequenceError

_LINE_BREAK = re.compile(r"\r\n|\r|\n")
_WHITESPACE = {9, 10, 13, 32}
_JAVA_TRIM = "".join(chr(c) for c in range(33))  # String.trim() strips chars <= ' '


@dataclass(frozen=True)
class ParsedSequence:
    """A sequence read from a file. Ported from ``jaligner.Sequence`` (fields used)."""

    residues: str
    name: str | None = None
    description: str | None = None


def prepare(text: str) -> str:
    """Trim, upper-case and drop whitespace. Ported from ``SequenceParser.prepare()``.

    The whitelist check of the original is not applied here (ADR 0007/0008).
    """
    copy = text.strip(_JAVA_TRIM).upper()
    return "".join(c for c in copy if ord(c) not in _WHITESPACE)


def _split_header(header: str) -> tuple[str, str]:
    """Return ``(name, description)`` for a header line without its ``>``."""
    line = header.strip(_JAVA_TRIM)
    index = 0
    while index < len(line) and line[index] not in " \t":
        index += 1
    name = line[:index]
    tokens = [t for t in name.split("|") if t]
    if tokens:
        name = tokens[-1]  # the original keeps the last token
    description = "" if index + 1 > len(line) else line[index + 1 :]
    return name, description


def _empty_message(source: str, label: str, why: str) -> str:
    which = f"sequence {label}" if label else "sequence"
    return f"{which} is empty ({why}): {source}"


def parse_sequence_text(text: str, source: str = "<string>", label: str = "") -> ParsedSequence:
    """Parse the contents of a sequence file.

    Ported from ``SequenceParser.parse(File)``. Raises ``EmptySequenceError``
    naming ``source`` (and ``label``, e.g. "A" or "B", the position of the
    sequence in the alignment) when nothing remains (ADR 0006). The original raised for a
    file with no lines at all but let a header-only or blank record through as
    an empty sequence; both are errors here.
    """
    lines = _LINE_BREAK.split(text)
    if lines and lines[-1] == "":
        lines.pop()  # BufferedReader.readLine() never yields a trailing empty line
    if not lines:
        raise EmptySequenceError(_empty_message(source, label, "the file has no lines"))

    name: str | None = None
    description: str | None = None
    parts: list[str] = []
    first = lines[0]
    if first.startswith(">"):
        name, description = _split_header(first[1:])
    else:
        parts.append(prepare(first))
    parts.extend(prepare(line) for line in lines[1:])
    residues = "".join(parts)
    if not residues:
        raise EmptySequenceError(_empty_message(source, label, "no residues after parsing"))
    return ParsedSequence(residues, name, description)


def read_sequence(path: str | Path, label: str = "") -> ParsedSequence:
    """Read and parse a FASTA or plain sequence file.

    Ported from ``SequenceParser.parse(File)``.
    """
    p = Path(path)
    text = p.read_text(encoding="utf-8", errors="replace")
    return parse_sequence_text(text, source=str(p), label=label)
