# Cross-check report

Generated: 2026-12-20T11:50:03Z

Three-way score comparison. Agreement between the port and the Java
original alone is not acceptance â€” EMBOSS water is the independent
witness. See harness/compare.py for verdict definitions.

| case | params | jaligner | jaligner_py | emboss water | verdict |
|---|---|---|---|---|---|
| antibody-vh-self-mutated | BLOSUM62/10.0/0.5 | 498 | — | 498 | INCOMPLETE |
| antibody-vh-self-mutated | BLOSUM62/10.0/1.0 | 498 | — | 498 | INCOMPLETE |
| antibody-vh-self-mutated | BLOSUM62/12.0/2.0 | 498 | — | 498 | INCOMPLETE |
| antibody-vh-self-mutated | BLOSUM50/10.0/0.5 | 633 | — | 633 | INCOMPLETE |
| antibody-vh-vl | BLOSUM62/10.0/0.5 | 100.5 | — | 100.5 | INCOMPLETE |
| antibody-vh-vl | BLOSUM62/10.0/1.0 | 95 | — | 95 | INCOMPLETE |
| antibody-vh-vl | BLOSUM62/12.0/2.0 | 80 | — | 80 | INCOMPLETE |
| antibody-vh-vl | BLOSUM50/10.0/0.5 | 154 | — | 154 | INCOMPLETE |
| empty-a | BLOSUM62/10.0/0.5 | — | — | — | INCOMPLETE |
| empty-a | BLOSUM62/10.0/1.0 | — | — | — | INCOMPLETE |
| empty-a | BLOSUM62/12.0/2.0 | — | — | — | INCOMPLETE |
| empty-a | BLOSUM50/10.0/0.5 | — | — | — | INCOMPLETE |
| gapped-input | BLOSUM62/10.0/0.5 | 321 | — | 310 | INCOMPLETE |
| gapped-input | BLOSUM62/10.0/1.0 | 321 | — | 309 | INCOMPLETE |
| gapped-input | BLOSUM62/12.0/2.0 | 321 | — | 305 | INCOMPLETE |
| gapped-input | BLOSUM50/10.0/0.5 | 407 | — | 396 | INCOMPLETE |
| identical | BLOSUM62/10.0/0.5 | 339 | — | 339 | INCOMPLETE |
| identical | BLOSUM62/10.0/1.0 | 339 | — | 339 | INCOMPLETE |
| identical | BLOSUM62/12.0/2.0 | 339 | — | 339 | INCOMPLETE |
| identical | BLOSUM50/10.0/0.5 | 430 | — | 430 | INCOMPLETE |
| local-in-noise | BLOSUM62/10.0/0.5 | 159.5 | — | 159.5 | INCOMPLETE |
| local-in-noise | BLOSUM62/10.0/1.0 | 150 | — | 150 | INCOMPLETE |
| local-in-noise | BLOSUM62/12.0/2.0 | 145 | — | 145 | INCOMPLETE |
| local-in-noise | BLOSUM50/10.0/0.5 | 225 | — | 225 | INCOMPLETE |
| long-2000 | BLOSUM62/10.0/0.5 | 271 | — | 271 | INCOMPLETE |
| long-2000 | BLOSUM62/10.0/1.0 | 68 | — | 68 | INCOMPLETE |
| long-2000 | BLOSUM62/12.0/2.0 | 50 | — | 50 | INCOMPLETE |
| long-2000 | BLOSUM50/10.0/0.5 | 1181.5 | — | 1181.5 | INCOMPLETE |
| long-gap-20 | BLOSUM62/10.0/0.5 | 211.5 | — | 211.5 | INCOMPLETE |
| long-gap-20 | BLOSUM62/10.0/1.0 | 202 | — | 202 | INCOMPLETE |
| long-gap-20 | BLOSUM62/12.0/2.0 | 181 | — | 181 | INCOMPLETE |
| long-gap-20 | BLOSUM50/10.0/0.5 | 272.5 | — | 272.5 | INCOMPLETE |
| lowercase | BLOSUM62/10.0/0.5 | 339 | — | 339 | INCOMPLETE |
| lowercase | BLOSUM62/10.0/1.0 | 339 | — | 339 | INCOMPLETE |
| lowercase | BLOSUM62/12.0/2.0 | 339 | — | 339 | INCOMPLETE |
| lowercase | BLOSUM50/10.0/0.5 | 430 | — | 430 | INCOMPLETE |
| nonstandard-residues | BLOSUM62/10.0/0.5 | 132 | — | 132 | INCOMPLETE |
| nonstandard-residues | BLOSUM62/10.0/1.0 | 132 | — | 132 | INCOMPLETE |
| nonstandard-residues | BLOSUM62/12.0/2.0 | 132 | — | 132 | INCOMPLETE |
| nonstandard-residues | BLOSUM50/10.0/0.5 | 165 | — | 165 | INCOMPLETE |
| single-gap-1 | BLOSUM62/10.0/0.5 | 325 | — | 325 | INCOMPLETE |
| single-gap-1 | BLOSUM62/10.0/1.0 | 325 | — | 325 | INCOMPLETE |
| single-gap-1 | BLOSUM62/12.0/2.0 | 323 | — | 323 | INCOMPLETE |
| single-gap-1 | BLOSUM50/10.0/0.5 | 415 | — | 415 | INCOMPLETE |
| single-gap-2 | BLOSUM62/10.0/0.5 | 320.5 | — | 320.5 | INCOMPLETE |
| single-gap-2 | BLOSUM62/10.0/1.0 | 320 | — | 320 | INCOMPLETE |
| single-gap-2 | BLOSUM62/12.0/2.0 | 317 | — | 317 | INCOMPLETE |
| single-gap-2 | BLOSUM50/10.0/0.5 | 409.5 | — | 409.5 | INCOMPLETE |
| single-gap-3 | BLOSUM62/10.0/0.5 | 316 | — | 316 | INCOMPLETE |
| single-gap-3 | BLOSUM62/10.0/1.0 | 315 | — | 315 | INCOMPLETE |
| single-gap-3 | BLOSUM62/12.0/2.0 | 311 | — | 311 | INCOMPLETE |
| single-gap-3 | BLOSUM50/10.0/0.5 | 404 | — | 404 | INCOMPLETE |
| single-residue | BLOSUM62/10.0/0.5 | 5 | — | -3.40282e+38 | INCOMPLETE |
| single-residue | BLOSUM62/10.0/1.0 | 5 | — | -3.40282e+38 | INCOMPLETE |
| single-residue | BLOSUM62/12.0/2.0 | 5 | — | -3.40282e+38 | INCOMPLETE |
| single-residue | BLOSUM50/10.0/0.5 | 7 | — | -3.40282e+38 | INCOMPLETE |
| single-substitution | BLOSUM62/10.0/0.5 | 334 | — | 334 | INCOMPLETE |
| single-substitution | BLOSUM62/10.0/1.0 | 334 | — | 334 | INCOMPLETE |
| single-substitution | BLOSUM62/12.0/2.0 | 334 | — | 334 | INCOMPLETE |
| single-substitution | BLOSUM50/10.0/0.5 | 424 | — | 424 | INCOMPLETE |
| unrelated | BLOSUM62/10.0/0.5 | 30 | — | 30 | INCOMPLETE |
| unrelated | BLOSUM62/10.0/1.0 | 30 | — | 30 | INCOMPLETE |
| unrelated | BLOSUM62/12.0/2.0 | 30 | — | 30 | INCOMPLETE |
| unrelated | BLOSUM50/10.0/0.5 | 44 | — | 44 | INCOMPLETE |

## Summary

- AGREE: 0
- PORT_DIVERGES: 0
- IMPLEMENTATIONS_DIVERGE: 0
- WITNESS_DEFECT_DOCUMENTED: 0
- INCOMPLETE: 64
