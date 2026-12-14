import pytest

from rs_task.gf import GF256

f = GF256()


def test_tables():
    assert f.exp[0] == 1
    assert f.exp[1] == 2
    assert f.exp[8] == 0x1D  # alpha^8 = x^4 + x^3 + x^2 + 1
    assert f.exp[255] == 1
    assert sorted(f.exp[:255]) == list(range(1, 256))  # alpha примитивен


def test_add_sub():
    assert f.add(0x53, 0xCA) == 0x99
    assert f.sub(0x53, 0xCA) == 0x99
    assert f.add(7, 7) == 0


def test_mul():
    assert f.mul(2, 0x80) == 0x1D
    assert f.mul(0, 5) == 0
    assert f.mul(1, 77) == 77
    assert f.mul(3, 7) == f.mul(7, 3)


def test_inv_and_div():
    for a in range(1, 256):
        assert f.mul(a, f.inv(a)) == 1
        assert f.div(a, a) == 1
    assert f.div(0, 5) == 0
    with pytest.raises(ZeroDivisionError):
        f.inv(0)
    with pytest.raises(ZeroDivisionError):
        f.div(5, 0)


def test_pow():
    assert f.pow(2, 8) == 0x1D
    assert f.pow(5, 0) == 1
    assert f.pow(0, 3) == 0
    assert f.pow(7, 255) == 1
    assert f.pow(3, -1) == f.inv(3)


def test_poly_add_mul():
    assert f.poly_add([1, 2, 3], [3]) == [1, 2, 0]
    assert f.poly_mul([1, 1], [1, 1]) == [1, 0, 1]  # (x+1)^2 = x^2+1
    assert f.poly_mul([1, 1], [1, 2]) == [1, 3, 2]


def test_poly_divmod():
    assert f.poly_divmod([1, 0, 1], [1, 1]) == ([1, 1], [0])
    a, b = [5, 7, 1, 9, 3], [2, 1, 4]
    q, r = f.poly_divmod(a, b)
    assert f.poly_add(f.poly_mul(q, b), r) == a


def test_poly_eval_deriv_roots():
    assert f.poly_eval([1, 0, 1], 1) == 0
    assert f.poly_eval([1, 2, 3], 0) == 3
    assert f.poly_deriv([1, 0, 1, 1]) == [1, 0, 1]
    assert f.poly_deriv([5]) == [0]
    p = f.poly_from_roots([1, 2, 4])
    assert p[0] == 1
    for r in (1, 2, 4):
        assert f.poly_eval(p, r) == 0
