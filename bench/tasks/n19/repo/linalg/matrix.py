"""Small dense matrices, stored as lists of rows."""

Matrix = list[list[float]]


def identity(size: int) -> Matrix:
    """Return the identity matrix of the given size."""
    return [[1.0 if row == column else 0.0 for column in range(size)] for row in range(size)]


def transpose(matrix: Matrix) -> Matrix:
    """Return the matrix with its rows turned into columns."""
    return [list(column) for column in zip(*matrix)]


def matmul(a: Matrix, b: Matrix) -> Matrix:
    """Return the matrix product of a and b."""
    size = len(a)
    result = [[0.0] * len(b[0]) for _ in range(size)]
    for i in range(size):
        for j in range(len(b[0])):
            for k in range(size):
                result[i][j] += a[i][k] * b[k][j]
    return result
