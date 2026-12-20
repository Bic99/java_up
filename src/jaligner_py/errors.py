"""Exception hierarchy for the port.

Origin: ADR 0001 (hierarchy), ADR 0004, 0006, 0007, 0008. The original has a
single ``SequenceParserException`` and ``MatrixLoaderException``; the port
splits them so callers can catch ``JAlignerError`` once.
"""

from __future__ import annotations


class JAlignerError(Exception):
    """Base class for every error the port raises deliberately."""


class SequenceError(JAlignerError):
    """A sequence is unusable."""


class EmptySequenceError(SequenceError, ValueError):
    """An empty or whitespace-only sequence (ADR 0006; legacy returned -Infinity)."""


class SequenceTooLongError(SequenceError):
    """A prepared sequence exceeds ``MAX_SEQUENCE_LENGTH`` (ADR 0012, Q-07)."""


class UnknownResidueError(SequenceError):
    """A residue the loaded matrix cannot score (ADR 0007)."""


class GapCharacterInInputError(SequenceError):
    """A ``-`` in an input sequence whose matrix does not define it (ADR 0008)."""


class MatrixError(JAlignerError):
    """A scoring matrix is unusable.

    Raised directly for malformed matrix files; ported from
    ``MatrixLoaderException``.
    """


class UndefinedResiduePairError(MatrixError):
    """A residue pair the matrix does not define (ADR 0004)."""
