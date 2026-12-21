"""JA-07: matrix loading preserves the original's tolerance (ADR 0004)."""

from __future__ import annotations

from pathlib import Path

import pytest

from jaligner_py.errors import MatrixError, UndefinedResiduePairError
from jaligner_py.io.matrices import load_matrix, parse_matrix

REPO = Path(__file__).resolve().parents[3]
BUNDLED = REPO / "src" / "jaligner_py" / "matrices"
LEGACY = REPO / "legacy" / "src" / "jaligner" / "matrix" / "matrices"
NAMES = sorted(p.name for p in LEGACY.iterdir())


def test_bundled_matrices_are_the_same_set_as_the_original() -> None:
    assert sorted(p.name for p in BUNDLED.iterdir()) == NAMES
    assert len(NAMES) > 60


@pytest.mark.parametrize("name", NAMES)
def test_bundled_matrix_is_byte_identical_to_the_original(name: str) -> None:
    assert (BUNDLED / name).read_bytes() == (LEGACY / name).read_bytes()


@pytest.mark.parametrize("name", NAMES)
def test_every_bundled_matrix_loads_and_dense_agrees_with_sparse(name: str) -> None:
    matrix = load_matrix(name)
    assert matrix.name == name
    rows = "".join(sorted({a for a, _ in matrix.scores}))
    cols = "".join(sorted({b for _, b in matrix.scores}))
    row_index, col_index, table = matrix.dense_table(rows, cols)
    # Every pair in the sparse mapping must come back from the dense table.
    for (a, b), value in matrix.scores.items():
        assert table[row_index[a]][col_index[b]] == value
    # And the dense table holds nothing the sparse mapping lacks.
    assert sum(len(r) for r in table) == len(rows) * len(cols)


def test_blosum62_values_quoted_in_the_adrs() -> None:
    m = load_matrix("BLOSUM62")
    assert m.score("M", "M") == 5.0
    assert m.score("*", "*") == 1.0
    assert m.score("*", "E") == -4.0
    assert m.defines("X")
    assert not m.defines("-")
    assert not m.defines("J")
    assert not m.defines("U")


def test_comments_and_irregular_spacing_load() -> None:
    text = "# first comment\n  # indented comment\n\tA   C\nA 1\t-1  \n  C -1   2 extra\n"
    m = parse_matrix("custom", text)
    assert m.scores == {("A", "A"): 1.0, ("A", "C"): -1.0, ("C", "A"): -1.0, ("C", "C"): 2.0}


def test_asymmetric_matrix_keeps_both_directions() -> None:
    m = parse_matrix("asym", "A B\nA 1 5\nB -3 1\n")
    assert m.score("A", "B") == 5.0
    assert m.score("B", "A") == -3.0


def test_undefined_pair_raises_rather_than_scoring_zero() -> None:
    m = parse_matrix("tiny", "A B\nA 1 -1\nB -1 1\n")
    with pytest.raises(UndefinedResiduePairError) as err:
        m.score("A", "C")
    assert "tiny" in str(err.value)
    assert "'A'" in str(err.value)
    assert "'C'" in str(err.value)


def test_a_pair_defined_as_zero_is_not_undefined() -> None:
    m = parse_matrix("zero", "A B\nA 0 0\nB 0 0\n")
    assert m.score("A", "B") == 0.0


def test_scores_are_rounded_to_float32_like_java() -> None:
    m = parse_matrix("f", "A\nA 0.1\n")
    assert m.score("A", "A") == 0.10000000149011612


@pytest.mark.parametrize(
    "text",
    [
        "A B\nA 1 2\n\nB 1 2\n",  # blank line inside the data
        "A B\nA 1\n",  # row too short
        "A B\nA 1 x\n",  # not a number
        "# only comments\n",  # no header
        "\nA\nA 1\n",  # blank before header
    ],
)
def test_malformed_matrix_raises_matrix_error(text: str) -> None:
    with pytest.raises(MatrixError):
        parse_matrix("bad", text)


def test_unknown_bundled_name_and_missing_file_raise() -> None:
    with pytest.raises(MatrixError):
        load_matrix("NOSUCH")
    with pytest.raises(MatrixError):
        load_matrix(str(REPO / "nosuchdir" / "NOSUCH"))


def test_matrix_loads_from_a_file_path(tmp_path: Path) -> None:
    f = tmp_path / "mine"
    f.write_text("# c\nA\nA 3\n", encoding="utf-8")
    assert load_matrix(str(f)).score("A", "A") == 3.0
