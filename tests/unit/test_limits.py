"""JA-08: long sequences and the working size (ADR 0005).

The Gherkin's third scenario, a clear error above a documented maximum length,
is NOT implemented: no ADR sets the maximum (Q-07 is still open and needs the
bioinformaticians' realistic sequence length). Nothing here invents a cap.
"""

from __future__ import annotations

import random
import time

from test_api import run

from jaligner_py import align


def test_a_2000_residue_pair_aligns() -> None:
    assert run("long-2000", 10.0, 0.5).score == 271.0
    assert run("long-2000", 12.0, 2.0).score == 50.0


def test_realistic_working_size_is_well_under_a_second() -> None:
    rng = random.Random(20261219)
    residues = "ACDEFGHIKLMNPQRSTVWY"
    a = "".join(rng.choice(residues) for _ in range(120))
    b = "".join(rng.choice(residues) for _ in range(120))
    start = time.perf_counter()
    result = align(a, b, matrix="BLOSUM62", gap_open=10.0, gap_extend=0.5)
    elapsed = time.perf_counter() - start
    assert result.score > 0
    assert elapsed < 0.5, f"120x120 took {elapsed:.3f}s"
