# 0003. Traceback tie-breaking

Date: 2026-12-20
Accepted: 2026-12-20
Status: **Accepted**
Deciders: Product Owner (Terry) | ba-architect agent
Resolves: Q-06

## Context

When two or more moves into a cell score equally, the chosen direction decides
the reported alignment. The score is identical either way, so a mismatch here
produces the most confusing possible failure: correct scores, different
alignment strings. It is the classic false alarm in alignment ports, and the
harness will flag it as a defect unless the port matches exactly.

`construct()` computes three candidates and takes the maximum:

```java
f    = vDiagonal + similarityScore;   // DIAGONAL (match/mismatch)
g[j] = max(g[j] - e, v[j]     - o);   // UP   (vertical gap, gap in sequence 2)
h    = max(h    - e, v[j - 1] - o);   // LEFT (horizontal gap, gap in sequence 1)
v[j] = maximum(f, g[j], h, 0);
```

then assigns the direction by a chain of equality tests against the stored value:

```java
if      (v[j] == 0)     pointers[l] = Directions.STOP;
else if (v[j] == f)     pointers[l] = Directions.DIAGONAL;
else if (v[j] == g[j])  pointers[l] = Directions.UP;
else                    pointers[l] = Directions.LEFT;
```

Two facts follow, neither documented anywhere in the original.

### 1. The precedence is fixed and total

```
STOP  >  DIAGONAL  >  UP  >  LEFT
```

A diagonal move always beats a tying gap move. A vertical gap always beats a
tying horizontal gap. There is no randomness and no input dependence.

There is also a subtle consequence of `STOP` being tested first: when a cell's
value is `0` and a diagonal move also scores exactly `0`, the alignment
**terminates** rather than continuing diagonally. `Directions.STOP = 0` and the
traceback matrix boundaries are pre-filled with `STOP`, so this is consistent
with how the original bounds its local alignments — but it is a real behaviour
that a port written from the recurrence alone would get wrong.

### 2. It compares floats with `==`

This is safe here, but only incidentally. `v[j]` is assigned *from* one of
`f`, `g[j]`, `h` or `0` by `maximum()`, so the comparison is between identical
bit patterns, not between two independently computed near-equal values. Exact
float equality is reliable precisely because nothing is recomputed.

A port that restructured this — comparing against freshly recalculated
candidates, or reordering the arithmetic — could take a different branch on the
same input. The structure is load-bearing, not incidental.

## Options

**Option 1 — reproduce the precedence, port the structure.** Assign the cell
value, then compare the stored value against the stored candidates, in the same
order.
Cost: the port inherits a pattern (float `==`) that looks alarming to a
reviewer and needs a comment explaining why it is correct.

**Option 2 — reproduce the precedence, but compare with a tolerance.**
Cost: changes behaviour. Two candidates differing by less than the tolerance
would be treated as tied, and the precedence rule would then pick a move the
original did not. It replaces a correct exact comparison with an approximate
one, for aesthetic reasons.

**Option 3 — use an explicit priority enum and select by index.**
Cost: more code, but the precedence becomes a declared rule rather than an
emergent property of an if-chain, and the float comparison disappears from the
hot path.

## Decision

**Option 3**, preserving the exact precedence.

The port defines:

```python
class Direction(IntEnum):
    STOP = 0
    LEFT = 1
    DIAGONAL = 2
    UP = 3
```

(the numeric values are the original's, from `jaligner.Directions`, so the
traceback byte array can be compared directly against a captured one if we ever
need to), and selects the direction by walking candidates in the order
`STOP, DIAGONAL, UP, LEFT`, taking the first whose value equals the stored cell
value — comparing the *stored* value, exactly as the original does.

This keeps the behaviour bit-identical while making the precedence an explicit,
testable rule rather than something a reader must infer from the order of
`elif` branches.

## Consequences

**Makes easy:** the precedence is stated once, in one place, and a test can
assert it directly rather than inferring it from alignment output.

**Makes hard:** nothing material. A small indirection in the inner loop; see
ADR 0005 for why that is affordable.

**Guard required:** `tests/unit/core/` must contain a constructed
diagonal/vertical tie and a constructed vertical/horizontal tie, asserting the
chosen direction, plus a case where a zero-scoring diagonal meets a zero cell
and asserting that the alignment stops. Without these, a refactor can silently
reorder the precedence and every score still matches.

**Do not "fix" the float equality.** A future reviewer will flag it. The
comment in the port must explain that the comparands are assigned, not
recomputed, and that a tolerance would change which move is chosen.

## Numerical impact

**No score changes.** Reported alignment strings would change if the precedence
were altered, which is why this ADR exists — but under the chosen option they
do not.
