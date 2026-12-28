"""
The .py helpers next to the lessons are imported by the notebooks and published
as nmisp_py. Check them against answers known without the helpers.
"""
import importlib
import math
import pathlib
import sys

import matplotlib

matplotlib.use('Agg')

import numpy as np
import numpy.testing as nt
import pytest


REPO = pathlib.Path(__file__).resolve().parent.parent


def load(folder:str, name:str):
    sys.path.insert(0, str(REPO / folder))
    try:
        return importlib.import_module(name)
    finally:
        sys.path.pop(0)


rf = load('10_root_finding', 'root_finding')
num_int = load('30_num_int', 'num_int')
ode_solver = load('50_ode', 'ode_solver')
gauss_jordan = load('60_linear_algebra_2', 'gauss_jordan')
matrix = load('60_linear_algebra_2', 'matrix')
jacobi = load('60_linear_algebra_2', 'jacobi')


def slope(steps, errors) -> float:
    """Order of accuracy : slope of the error on a log-log plot."""
    return np.polyfit(np.log(steps), np.log(errors), 1)[0]


# --- 10_root_finding

def f_root(x):
    return x * x - 10


def test_sequential():
    x = rf.sequential(f_root, 0, 0.001, 0.01, 10)
    assert abs(f_root(x)) < 0.01


def test_sequential__not_found():
    assert rf.sequential(lambda x: x * x + 1, 0, 0.1, 0.01, 1) == 'Not Found'


@pytest.mark.parametrize('lower, upper, expected', (
    (0, 10, math.sqrt(10)),
    (-10, 0, -math.sqrt(10)),
))
def test_bisection(lower, upper, expected):
    assert rf.bisection(f_root, lower, upper, 1e-9) == pytest.approx(expected, abs=2e-9)


@pytest.mark.parametrize('f, lower, upper, expected', (
    (lambda x: x * x - 4, 0, 4, 2),     # first midpoint is the root
    (lambda x: x * x - 4, 0, 8, 2),     # second midpoint is the root
    (lambda x: x, -1, 1, 0),
))
def test_bisection__midpoint_is_exactly_the_root(f, lower, upper, expected):
    assert rf.bisection(f, lower, upper, 1e-6) == expected


def test_bisection__no_sign_change():
    with pytest.raises(ValueError):
        rf.bisection(f_root, 4, 10, 1e-6)


def test_newton_raphson():
    x = rf.newton_raphson(f_root, lambda x: 2 * x, 10, 1e-9)
    assert x == pytest.approx(math.sqrt(10), abs=1e-9)


# --- 30_num_int

@pytest.mark.parametrize('name, order', (
    ('num_int_0', 1), ('num_int_1', 2), ('num_int_2', 4),
))
def test_num_int__order(name, order):
    n_list = np.array([8, 16, 32, 64])
    exact = math.e - 1
    errors = [abs(getattr(num_int, name)(math.exp, 0, 1, n) - exact) for n in n_list]
    assert slope(1 / n_list, errors) == pytest.approx(order, abs=0.1)


def test_num_int_2__exact_for_cubic_and_odd_n():
    assert num_int.num_int_2(lambda x: x**3, 0, 2, 5) == pytest.approx(4)


# --- 50_ode

@pytest.mark.parametrize('name, order', (('euler', 1), ('heun', 2), ('rk4', 4)))
def test_ode__order(name, order):
    # dx/dt = t - x, x(0) = 1 : x = t - 1 + 2 exp(-t). Depends on both t and x.
    n_list = np.array([20, 40, 80, 160])
    exact = 2 * math.exp(-1)
    errors = []
    for n in n_list:
        t_array = np.linspace(0, 1, n + 1)
        t, x = getattr(ode_solver, name)(lambda t, x: t - x, t_array, 1.0)
        nt.assert_array_equal(t, t_array)
        assert len(x) == n + 1 and x[0] == 1.0
        errors.append(abs(x[-1] - exact))
    assert slope(1 / n_list, errors) == pytest.approx(order, abs=0.1)


@pytest.mark.parametrize('name', ('euler', 'heun', 'rk4'))
def test_ode__vector_state(name):
    # x'' = -x : (cos t, -sin t)
    t, x = getattr(ode_solver, name)(
        lambda t, x: np.array([x[1], -x[0]]), np.linspace(0, 1, 2001), np.array([1.0, 0.0]))
    nt.assert_allclose(x[-1], [math.cos(1), -math.sin(1)], atol=1e-3)


# --- 60_linear_algebra_2

A = [[2.0, 1.0, 3.0], [1.0, 66.0, -16.0], [3.0, -16.0, 18.0]]


@pytest.mark.parametrize('b_verbose', (False, True))
def test_gauss_jordan_inv(b_verbose):
    a = np.array([[2, 1, 3], [1, 5, -1], [4, -1, 8]])   # not symmetric, integers
    a_before = a.copy()
    nt.assert_allclose(gauss_jordan.inv(a, b_verbose=b_verbose) @ a, np.identity(3), atol=1e-12)
    nt.assert_array_equal(a, a_before)


def test_gauss_jordan_elimination__solves():
    b = np.array([[1.0], [2.0], [3.0]])
    x = gauss_jordan.elimination(np.hstack([np.array(A), b]), b_verbose=False)
    nt.assert_allclose(np.array(A) @ x, b, atol=1e-12)


def test_matrix():
    a, b = [[1, 2, 3], [4, 5, 6]], [[1, 0], [2, 1], [0, 3]]
    assert matrix.shape(a) == (2, 3)
    assert matrix.mul_mat(a, b) == (np.array(a) @ np.array(b)).tolist()
    assert [list(row) for row in matrix.transpose_mat(a)] == np.array(a).T.tolist()
    assert matrix.get_identity_matrix(2) == [[1, 0], [0, 1]]


def test_matrix_alloc__rows_are_separate():
    m = matrix.alloc_mat(2, 2)
    m[0][0] = 1.0
    assert m[1][0] == 0.0


def test_show_mat(capsys):
    matrix.show_mat([[1, 2.5], [-3, 1e-12]])
    assert capsys.readouterr().out == (
        '[[   1.000,   2.500],\n'
        ' [  -3.000,   0.000]]\n'
    )


def test_show_mat__form(capsys):
    matrix.show_mat([[1, 1e-12]], form='%g')
    assert capsys.readouterr().out == '[[1,1e-12]]\n'


def test_jacobi_eigenvalues__verbose(capsys):
    d_verbose, x_verbose = jacobi.eigenvalue_algorithm(A, b_verbose=True)
    assert 'mat_a001' in capsys.readouterr().out
    assert (d_verbose, x_verbose) == jacobi.eigenvalue_algorithm(A)


def test_jacobi_eigenvalues():
    a_before = [row[:] for row in A]
    snapshots = []
    d, x = jacobi.eigenvalue_algorithm(A, snapshots=snapshots)
    d, x = np.array(d), np.array(x)

    w = np.diag(d)
    nt.assert_allclose(d, np.diag(w), atol=1e-8)
    nt.assert_allclose(np.sort(w), np.linalg.eigvalsh(A), atol=1e-8)
    # each column of x is the eigenvector of the eigenvalue in the same column
    nt.assert_allclose(np.array(A) @ x, x * w, atol=1e-7)
    nt.assert_allclose(x.T @ x, np.identity(3), atol=1e-12)

    assert A == a_before
    assert snapshots[0] == A and len(snapshots) > 1
