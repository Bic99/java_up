#!/usr/bin/env python3
"""Generate the golden-master corpus deterministically. No model tokens needed.

Every case is reproducible from a fixed seed, so the corpus is identical on any
machine and can be regenerated rather than stored in git.

    python3 harness/make_corpus.py            # write corpus/
    python3 harness/make_corpus.py --list     # show what it would make

The single-gap cases (single-gap-1/2/3) are the ones that discriminate affine
gap conventions. tests/golden/ fails if they are absent.
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

SEED = 20261219
AA = "ACDEFGHIKLMNPQRSTVWY"

# A real antibody-ish VH framework fragment, used so at least some cases look
# like the intended application rather than random noise.
VH = (
    "EVQLVESGGGLVQPGGSLRLSCAASGFTFSSYAMSWVRQAPGKGLEWVSAISGSGGSTYYADSVKG"
    "RFTISRDNSKNTLYLQMNSLRAEDTAVYYCAK"
)
VL = (
    "DIQMTQSPSSLSASVGDRVTITCRASQSISSYLNWYQQKPGKAPKLLIYAASSLQSGVPSRFSGSG"
    "SGTDFTLTISSLQPEDFATYYCQQSYSTP"
)


# Machine-readable markers merged into meta.json (read by compare.py and
# tests/golden). A declared deviation is an ADR-sanctioned difference from the
# original; the port must raise exactly ``expected_error``.
EXTRA_META: dict[str, dict[str, object]] = {
    "empty-a": {
        "declared_deviation": {"adr": "0006", "expected_error": "EmptySequenceError"},
    },
    "gapped-input": {
        "declared_deviation": {"adr": "0008", "expected_error": "GapCharacterInInputError"},
    },
    "residue-j-o": {
        "no_legacy_reference": {
            "adr": "0007",
            "reason": "the original's SequenceParser rejects J and O, so there is no "
                      "captured score; no expected/ directory exists for this case",
            "port_expected_error": "UnknownResidueError",
            "matrices": ["BLOSUM62", "BLOSUM50"],
        },
    },
}


def _rand(rng: random.Random, n: int) -> str:
    return "".join(rng.choice(AA) for _ in range(n))


def build() -> dict[str, tuple[str, str, str]]:
    """case id -> (seq a, seq b, what this case is testing)."""
    rng = random.Random(SEED)
    base = _rand(rng, 60)
    cases: dict[str, tuple[str, str, str]] = {}

    cases["identical"] = (base, base, "trivial maximal self-alignment")
    cases["unrelated"] = (
        _rand(rng, 60), _rand(rng, 60),
        "two independent random sequences; near-zero local score",
    )
    cases["single-substitution"] = (
        base, base[:30] + ("A" if base[30] != "A" else "C") + base[31:],
        "one mismatch; isolates the substitution matrix lookup",
    )

    # The discriminators. A gap of length n costs either
    #   open + n*extend      or      open + (n-1)*extend
    # depending on convention. Comparing n=1,2,3 pins down which.
    for n in (1, 2, 3):
        cases[f"single-gap-{n}"] = (
            base,
            base[:30] + base[30 + n:],
            f"deletion of exactly {n} residue(s) -- AFFINE GAP DISCRIMINATOR: "
            f"a JAligner/EMBOSS delta equal to the extend penalty here means "
            f"the two disagree on whether gap-open includes the first extend",
        )

    cases["long-gap-20"] = (
        base, base[:20] + base[40:],
        "20-residue deletion; affine penalty should dominate",
    )
    cases["local-in-noise"] = (
        _rand(rng, 40) + base[:25] + _rand(rng, 40),
        _rand(rng, 40) + base[:25] + _rand(rng, 40),
        "shared motif inside unrelated flanks; the point of local alignment",
    )
    cases["empty-a"] = ("", base, "zero-length input; defined behaviour or error?")
    cases["single-residue"] = ("M", base, "length-1 input")
    cases["nonstandard-residues"] = (
        "MXBZUA" + base[:20], "MXBZUA" + base[:20],
        "X B Z U -- scored from matrix, treated as mismatch, or rejected?",
    )
    cases["lowercase"] = (
        base.lower(), base,
        "case sensitivity; silent uppercasing is a behaviour change",
    )
    cases["antibody-vh-vl"] = (
        VH, VL, "real antibody variable domains; the intended application",
    )
    cases["antibody-vh-self-mutated"] = (
        VH, VH[:40] + "D" + VH[41:],
        "VH against a point variant; the actual biologics use case",
    )
    cases["gapped-input"] = (
        base[:20] + "---" + base[23:], base,
        "a row lifted from an existing alignment: '-' passes validation and "
        "scores 0.0 against every residue because BLOSUM62 has no '-' entry. "
        "DECLARED DEVIATION: the port raises GapCharacterInInputError (ADR 0008)",
    )
    cases["long-2000"] = (
        _rand(rng, 2000), _rand(rng, 2000),
        "performance and any fixed-array or overflow limits",
    )
    # Added after the original cases and drawing no random numbers, so every
    # earlier case is byte-identical to a previous run.
    cases["star-residue"] = (
        "ACD*FGHIK", "ACDEFGHIKLMNPQRSTVWY",
        "'*' is whitelisted AND defined by BLOSUM62 (*:E = -4); ADR 0008's own "
        "example. Scoring it 0.0 instead would give 48.0, not 44.0",
    )
    cases["residue-j-o"] = (
        base[:10] + "J" + base[10:30], base[:10] + "O" + base[10:30],
        "J (Leu/Ile) and O (pyrrolysine): rejected by the original, matrix-"
        "dependent in the port (ADR 0007). NO LEGACY REFERENCE: the jar refuses "
        "this input, so the case is tested against the port's specified behaviour",
    )
    return cases


def write(root: Path, cases: dict[str, tuple[str, str, str]]) -> None:
    for case_id, (a, b, why) in cases.items():
        d = root / case_id
        d.mkdir(parents=True, exist_ok=True)
        (d / "a.fasta").write_text(
            f">{case_id}_a\n{a}\n" if a else f">{case_id}_a\n\n", newline="\n"
        )
        (d / "b.fasta").write_text(
            f">{case_id}_b\n{b}\n" if b else f">{case_id}_b\n\n", newline="\n"
        )
        meta: dict[str, object] = {
            "case": case_id,
            "testing": why,
            "len_a": len(a),
            "len_b": len(b),
            "seed": SEED,
            "generator": "harness/make_corpus.py",
        }
        meta.update(EXTRA_META.get(case_id, {}))
        (d / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", newline="\n")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("corpus"))
    ap.add_argument("--list", action="store_true")
    args = ap.parse_args()

    cases = build()
    if args.list:
        for cid, (a, b, why) in cases.items():
            print(f"{cid:28s} len {len(a):>5}/{len(b):<5}  {why}")
        return 0

    write(args.root, cases)
    print(f"wrote {len(cases)} cases to {args.root}/")
    print("next: harness/crosscheck_sweep.sh")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
