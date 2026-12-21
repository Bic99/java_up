# Cross-check report

Generated: 2026-12-20T17:45:35Z

Three-way score comparison. Agreement between the port and the Java
original alone is not acceptance — EMBOSS water is the independent
witness. See harness/compare.py for verdict definitions.

| case | params | jaligner | jaligner_py | emboss water | verdict |
|---|---|---|---|---|---|
| antibody-vh-self-mutated | BLOSUM62/10.0/0.5 | 498 | 498 | 498 | AGREE |
| antibody-vh-self-mutated | BLOSUM62/10.0/1.0 | 498 | 498 | 498 | AGREE |
| antibody-vh-self-mutated | BLOSUM62/12.0/2.0 | 498 | 498 | 498 | AGREE |
| antibody-vh-self-mutated | BLOSUM50/10.0/0.5 | 633 | 633 | 633 | AGREE |
| antibody-vh-vl | BLOSUM62/10.0/0.5 | 100.5 | 100.5 | 100.5 | AGREE |
| antibody-vh-vl | BLOSUM62/10.0/1.0 | 95 | 95 | 95 | AGREE |
| antibody-vh-vl | BLOSUM62/12.0/2.0 | 80 | 80 | 80 | AGREE |
| antibody-vh-vl | BLOSUM50/10.0/0.5 | 154 | 154 | 154 | AGREE |
| empty-a | BLOSUM62/10.0/0.5 | — | EmptySequenceError | — | DECLARED_DEVIATION |
| empty-a | BLOSUM62/10.0/1.0 | — | EmptySequenceError | — | DECLARED_DEVIATION |
| empty-a | BLOSUM62/12.0/2.0 | — | EmptySequenceError | — | DECLARED_DEVIATION |
| empty-a | BLOSUM50/10.0/0.5 | — | EmptySequenceError | — | DECLARED_DEVIATION |
| gapped-input | BLOSUM62/10.0/0.5 | 321 | GapCharacterInInputError | 310 | DECLARED_DEVIATION |
| gapped-input | BLOSUM62/10.0/1.0 | 321 | GapCharacterInInputError | 309 | DECLARED_DEVIATION |
| gapped-input | BLOSUM62/12.0/2.0 | 321 | GapCharacterInInputError | 305 | DECLARED_DEVIATION |
| gapped-input | BLOSUM50/10.0/0.5 | 407 | GapCharacterInInputError | 396 | DECLARED_DEVIATION |
| identical | BLOSUM62/10.0/0.5 | 339 | 339 | 339 | AGREE |
| identical | BLOSUM62/10.0/1.0 | 339 | 339 | 339 | AGREE |
| identical | BLOSUM62/12.0/2.0 | 339 | 339 | 339 | AGREE |
| identical | BLOSUM50/10.0/0.5 | 430 | 430 | 430 | AGREE |
| local-in-noise | BLOSUM62/10.0/0.5 | 159.5 | 159.5 | 159.5 | AGREE |
| local-in-noise | BLOSUM62/10.0/1.0 | 150 | 150 | 150 | AGREE |
| local-in-noise | BLOSUM62/12.0/2.0 | 145 | 145 | 145 | AGREE |
| local-in-noise | BLOSUM50/10.0/0.5 | 225 | 225 | 225 | AGREE |
| long-2000 | BLOSUM62/10.0/0.5 | 271 | 271 | 271 | AGREE |
| long-2000 | BLOSUM62/10.0/1.0 | 68 | 68 | 68 | AGREE |
| long-2000 | BLOSUM62/12.0/2.0 | 50 | 50 | 50 | AGREE |
| long-2000 | BLOSUM50/10.0/0.5 | 1181.5 | 1181.5 | 1181.5 | AGREE |
| long-gap-20 | BLOSUM62/10.0/0.5 | 211.5 | 211.5 | 211.5 | AGREE |
| long-gap-20 | BLOSUM62/10.0/1.0 | 202 | 202 | 202 | AGREE |
| long-gap-20 | BLOSUM62/12.0/2.0 | 181 | 181 | 181 | AGREE |
| long-gap-20 | BLOSUM50/10.0/0.5 | 272.5 | 272.5 | 272.5 | AGREE |
| lowercase | BLOSUM62/10.0/0.5 | 339 | 339 | 339 | AGREE |
| lowercase | BLOSUM62/10.0/1.0 | 339 | 339 | 339 | AGREE |
| lowercase | BLOSUM62/12.0/2.0 | 339 | 339 | 339 | AGREE |
| lowercase | BLOSUM50/10.0/0.5 | 430 | 430 | 430 | AGREE |
| nonstandard-residues | BLOSUM62/10.0/0.5 | 132 | 132 | 132 | AGREE |
| nonstandard-residues | BLOSUM62/10.0/1.0 | 132 | 132 | 132 | AGREE |
| nonstandard-residues | BLOSUM62/12.0/2.0 | 132 | 132 | 132 | AGREE |
| nonstandard-residues | BLOSUM50/10.0/0.5 | 165 | 165 | 165 | AGREE |
| single-gap-1 | BLOSUM62/10.0/0.5 | 325 | 325 | 325 | AGREE |
| single-gap-1 | BLOSUM62/10.0/1.0 | 325 | 325 | 325 | AGREE |
| single-gap-1 | BLOSUM62/12.0/2.0 | 323 | 323 | 323 | AGREE |
| single-gap-1 | BLOSUM50/10.0/0.5 | 415 | 415 | 415 | AGREE |
| single-gap-2 | BLOSUM62/10.0/0.5 | 320.5 | 320.5 | 320.5 | AGREE |
| single-gap-2 | BLOSUM62/10.0/1.0 | 320 | 320 | 320 | AGREE |
| single-gap-2 | BLOSUM62/12.0/2.0 | 317 | 317 | 317 | AGREE |
| single-gap-2 | BLOSUM50/10.0/0.5 | 409.5 | 409.5 | 409.5 | AGREE |
| single-gap-3 | BLOSUM62/10.0/0.5 | 316 | 316 | 316 | AGREE |
| single-gap-3 | BLOSUM62/10.0/1.0 | 315 | 315 | 315 | AGREE |
| single-gap-3 | BLOSUM62/12.0/2.0 | 311 | 311 | 311 | AGREE |
| single-gap-3 | BLOSUM50/10.0/0.5 | 404 | 404 | 404 | AGREE |
| single-residue | BLOSUM62/10.0/0.5 | 5 | 5 | -3.40282e+38 | WITNESS_DEFECT_DOCUMENTED |
| single-residue | BLOSUM62/10.0/1.0 | 5 | 5 | -3.40282e+38 | WITNESS_DEFECT_DOCUMENTED |
| single-residue | BLOSUM62/12.0/2.0 | 5 | 5 | -3.40282e+38 | WITNESS_DEFECT_DOCUMENTED |
| single-residue | BLOSUM50/10.0/0.5 | 7 | 7 | -3.40282e+38 | WITNESS_DEFECT_DOCUMENTED |
| single-substitution | BLOSUM62/10.0/0.5 | 334 | 334 | 334 | AGREE |
| single-substitution | BLOSUM62/10.0/1.0 | 334 | 334 | 334 | AGREE |
| single-substitution | BLOSUM62/12.0/2.0 | 334 | 334 | 334 | AGREE |
| single-substitution | BLOSUM50/10.0/0.5 | 424 | 424 | 424 | AGREE |
| star-residue | BLOSUM62/10.0/0.5 | 44 | 44 | 44 | AGREE |
| star-residue | BLOSUM62/10.0/1.0 | 44 | 44 | 44 | AGREE |
| star-residue | BLOSUM62/12.0/2.0 | 44 | 44 | 44 | AGREE |
| star-residue | BLOSUM50/10.0/0.5 | 58 | 58 | 58 | AGREE |
| unrelated | BLOSUM62/10.0/0.5 | 30 | 30 | 30 | AGREE |
| unrelated | BLOSUM62/10.0/1.0 | 30 | 30 | 30 | AGREE |
| unrelated | BLOSUM62/12.0/2.0 | 30 | 30 | 30 | AGREE |
| unrelated | BLOSUM50/10.0/0.5 | 44 | 44 | 44 | AGREE |

## Summary

- AGREE: 56
- PORT_DIVERGES: 0
- IMPLEMENTATIONS_DIVERGE: 0
- WITNESS_DEFECT_DOCUMENTED: 4
- DECLARED_DEVIATION: 8
- INCOMPLETE: 0

## Cases with no legacy reference (not compared)

The original rejects these inputs, so there is no jar score and no row
above. They are covered by tests/golden against the port's specified
behaviour (ADR 0007).

- residue-j-o
