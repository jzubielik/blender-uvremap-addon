"""Run inside Blender: make bpy-one FILE=tests/bpy/test_asset.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy  # noqa: E402

from uvremap_addon.core.asset import (  # noqa: E402
    assign_image_material,
    build_blob,
    make_test_texture,
)
from uvremap_addon.core.params import AssetParams  # noqa: E402
from uvremap_addon.core.topo import uv_triangles  # noqa: E402
from uvremap_addon.core.uvmetrics import uv_area_sum, uv_in_bounds, uv_overlap_ratio  # noqa: E402


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    params = AssetParams(subdivisions=3, texture_size=128, seed=5)

    blob = build_blob(params)
    assert blob.type == "MESH"
    tri_count = len(blob.data.loop_triangles) or len(blob.data.polygons)
    assert tri_count >= 320, f"subdiv 3 icosphere should have >=320 tris, got {tri_count}"
    assert blob.data.uv_layers.active is not None, "blob must be unwrapped"

    tris = uv_triangles(blob)
    assert uv_in_bounds(tris), "UVs must stay in [0,1]"
    assert 0.05 < uv_area_sum(tris) <= 1.2, f"suspicious UV area sum {uv_area_sum(tris)}"
    assert uv_overlap_ratio(tris, grid=64) < 0.05, "smart-projected blob should not overlap"

    # determinism
    z0 = [round(v.co.z, 6) for v in blob.data.vertices[:20]]
    blob2 = build_blob(params)
    assert [round(v.co.z, 6) for v in blob2.data.vertices[:20]] == z0

    img = make_test_texture("TestTex", params.texture_size)
    assert img.size[0] == params.texture_size
    px = list(img.pixels)
    n = len(px) // 4
    mean = sum(px[i * 4] for i in range(n)) / n
    var = sum((px[i * 4] - mean) ** 2 for i in range(n)) / n
    assert var > 0.01, "test texture must be strongly non-uniform"

    mat = assign_image_material(blob, img)
    assert blob.data.materials[0] is mat
    assert any(node.bl_idname == "ShaderNodeTexImage" for node in mat.node_tree.nodes)
    print("OK asset")


main()
