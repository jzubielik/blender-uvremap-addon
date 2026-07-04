"""UV metrics + PSNR — pure Python, the pytest heart of this demo."""

import pytest

from uvremap_addon.core.params import ParamsError
from uvremap_addon.core.uvmetrics import (
    psnr,
    tri_area,
    uv_area_sum,
    uv_in_bounds,
    uv_overlap_ratio,
)

SQUARE = [
    ((0.0, 0.0), (1.0, 0.0), (1.0, 1.0)),
    ((0.0, 0.0), (1.0, 1.0), (0.0, 1.0)),
]


def test_tri_area_right_triangle():
    assert tri_area(((0.0, 0.0), (1.0, 0.0), (0.0, 1.0))) == pytest.approx(0.5)


def test_area_sum_of_unit_square():
    assert uv_area_sum(SQUARE) == pytest.approx(1.0)


def test_in_bounds():
    assert uv_in_bounds(SQUARE)
    assert not uv_in_bounds([((0.0, 0.0), (1.2, 0.0), (0.0, 1.0))])


def test_no_overlap_on_disjoint_layout():
    tris = [
        ((0.0, 0.0), (0.4, 0.0), (0.0, 0.4)),
        ((0.6, 0.6), (1.0, 0.6), (0.6, 1.0)),
    ]
    assert uv_overlap_ratio(tris, grid=64) == 0.0


def test_full_overlap_of_duplicated_triangle():
    t = ((0.1, 0.1), (0.9, 0.1), (0.1, 0.9))
    assert uv_overlap_ratio([t, t], grid=64) == pytest.approx(1.0)


def test_partial_overlap_is_between():
    a = ((0.0, 0.0), (0.6, 0.0), (0.0, 0.6))
    b = ((0.3, 0.0), (0.9, 0.0), (0.3, 0.6))
    ratio = uv_overlap_ratio([a, b], grid=64)
    assert 0.0 < ratio < 1.0


def test_psnr_identical_is_capped():
    a = [(0.2, 0.4, 0.6)] * 10
    assert psnr(a, list(a)) == 99.0


def test_psnr_black_vs_white_is_zero():
    a = [(0.0, 0.0, 0.0)] * 10
    b = [(1.0, 1.0, 1.0)] * 10
    assert psnr(a, b) == pytest.approx(0.0, abs=1e-6)


def test_psnr_orders_by_similarity():
    src = [(0.5, 0.5, 0.5)] * 10
    close = [(0.55, 0.5, 0.5)] * 10
    far = [(0.9, 0.1, 0.3)] * 10
    assert psnr(src, close) > psnr(src, far)


def test_psnr_length_mismatch_raises():
    with pytest.raises(ParamsError, match="length"):
        psnr([(0, 0, 0)], [])
