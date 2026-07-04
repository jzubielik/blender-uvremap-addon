"""UV-layout metrics and PSNR — pure Python, unit-tested without Blender.

The bpy layer extracts UV triangles / pixel samples; all judgement math
(coverage, overlaps, PSNR) lives here where pytest can reach it.
"""

from __future__ import annotations

import math

from .params import ParamsError

UV = tuple[float, float]
Tri = tuple[UV, UV, UV]
RGB = tuple[float, float, float]


def tri_area(t: Tri) -> float:
    (ax, ay), (bx, by), (cx, cy) = t
    return abs((bx - ax) * (cy - ay) - (cx - ax) * (by - ay)) / 2.0


def uv_area_sum(tris: list[Tri]) -> float:
    return sum(tri_area(t) for t in tris)


def uv_in_bounds(tris: list[Tri], eps: float = 1e-4) -> bool:
    return all(-eps <= c <= 1 + eps for t in tris for p in t for c in p)


def uv_overlap_ratio(tris: list[Tri], grid: int = 128) -> float:
    """Rasterize triangles on a grid; ratio = cells hit >= 2 times / cells hit >= 1."""
    counts = bytearray(grid * grid)
    for t in tris:
        xs = [p[0] for p in t]
        ys = [p[1] for p in t]
        gx0 = max(0, int(min(xs) * grid))
        gx1 = min(grid - 1, int(max(xs) * grid))
        gy0 = max(0, int(min(ys) * grid))
        gy1 = min(grid - 1, int(max(ys) * grid))
        for gy in range(gy0, gy1 + 1):
            cy = (gy + 0.5) / grid
            for gx in range(gx0, gx1 + 1):
                if _point_in_tri(((gx + 0.5) / grid, cy), t):
                    idx = gy * grid + gx
                    if counts[idx] < 255:
                        counts[idx] += 1
    covered = sum(1 for c in counts if c >= 1)
    if covered == 0:
        return 0.0
    return sum(1 for c in counts if c >= 2) / covered


def _point_in_tri(p: UV, t: Tri, eps: float = 1e-9) -> bool:
    (ax, ay), (bx, by), (cx, cy) = t
    d1 = (p[0] - bx) * (ay - by) - (ax - bx) * (p[1] - by)
    d2 = (p[0] - cx) * (by - cy) - (bx - cx) * (p[1] - cy)
    d3 = (p[0] - ax) * (cy - ay) - (cx - ax) * (p[1] - ay)
    has_neg = (d1 < -eps) or (d2 < -eps) or (d3 < -eps)
    has_pos = (d1 > eps) or (d2 > eps) or (d3 > eps)
    return not (has_neg and has_pos)


def psnr(a: list[RGB], b: list[RGB]) -> float:
    """Peak signal-to-noise ratio over paired 0..1 RGB samples, capped at 99 dB."""
    if len(a) != len(b) or not a:
        raise ParamsError(f"psnr needs equal-length non-empty sample lists ({len(a)} vs {len(b)})")
    mse = sum((ca - cb) ** 2 for pa, pb in zip(a, b) for ca, cb in zip(pa, pb)) / (3 * len(a))
    if mse <= 1e-12:
        return 99.0
    return min(99.0, 10.0 * math.log10(1.0 / mse))
