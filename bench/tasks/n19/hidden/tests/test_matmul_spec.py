import pytest

from linalg.matrix import identity, matmul


def test_row_times_column():
    assert matmul([[1, 2, 3]], [[4], [5], [6]]) == [[32]]


def test_column_times_row():
    assert matmul([[1], [2]], [[3, 4, 5]]) == [[3, 4, 5], [6, 8, 10]]


def test_result_has_the_rows_of_a_and_the_columns_of_b():
    a = [[1, 0], [0, 1], [1, 1]]
    b = [[1, 2, 3, 4], [5, 6, 7, 8]]
    assert matmul(a, b) == [[1, 2, 3, 4], [5, 6, 7, 8], [6, 8, 10, 12]]


def test_rectangular_times_identity():
    a = [[1, 2, 3], [4, 5, 6]]
    assert matmul(a, identity(3)) == a
    assert matmul(identity(2), a) == a


def test_inner_dimensions_must_match():
    with pytest.raises(ValueError):
        matmul([[1, 2]], [[1, 2]])
    with pytest.raises(ValueError):
        matmul([[1, 2, 3], [4, 5, 6]], [[1, 2], [3, 4]])


def test_empty_matrices_raise():
    for a, b in [([], [[1]]), ([[1]], []), ([[]], [[1]]), ([[1]], [[]]), ([], [])]:
        with pytest.raises(ValueError):
            matmul(a, b)


def test_rows_of_different_lengths_raise():
    with pytest.raises(ValueError):
        matmul([[1, 2], [3]], [[1], [2]])
    with pytest.raises(ValueError):
        matmul([[1, 2]], [[1, 2], [3]])
