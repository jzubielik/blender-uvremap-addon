"""Run inside Blender: make bpy-one FILE=tests/bpy/test_topo.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy  # noqa: E402

from uvremap_addon.core.asset import build_blob  # noqa: E402
from uvremap_addon.core.params import AssetParams, UnwrapParams  # noqa: E402
from uvremap_addon.core.topo import decimate, duplicate_object, smart_unwrap, uv_triangles  # noqa: E402
from uvremap_addon.core.uvmetrics import uv_in_bounds, uv_overlap_ratio  # noqa: E402


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    blob = build_blob(AssetParams(subdivisions=3, texture_size=64, seed=5))
    source_tris = len(blob.data.polygons)

    target = duplicate_object(blob, "BlobLow")
    assert target.name.startswith("BlobLow") and target.data is not blob.data

    decimate(target, 0.15)
    got = len(target.data.polygons)
    assert got < source_tris * 0.25, f"decimate 0.15 left {got}/{source_tris} polys"
    assert len(blob.data.polygons) == source_tris, "source must stay untouched"

    smart_unwrap(target, UnwrapParams())
    tris = uv_triangles(target)
    assert uv_in_bounds(tris)
    assert uv_overlap_ratio(tris, grid=64) < 0.05
    print("OK topo")


main()
