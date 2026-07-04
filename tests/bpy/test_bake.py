"""Run inside Blender: make bpy-one FILE=tests/bpy/test_bake.py
End-to-end bake correctness: PSNR between source texture and transferred texture."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy  # noqa: E402

from uvremap_addon.core.asset import assign_image_material, build_blob, make_test_texture  # noqa: E402
from uvremap_addon.core.bake import surface_samples, transfer_texture  # noqa: E402
from uvremap_addon.core.params import AssetParams, TransferParams, UnwrapParams  # noqa: E402
from uvremap_addon.core.topo import decimate, duplicate_object, smart_unwrap  # noqa: E402
from uvremap_addon.core.uvmetrics import psnr  # noqa: E402


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    src = build_blob(AssetParams(subdivisions=3, texture_size=256, seed=5))
    img = make_test_texture("SourceTex", 256)
    assign_image_material(src, img)

    tgt = duplicate_object(src, "BlobLow")
    decimate(tgt, 0.15)
    smart_unwrap(tgt, UnwrapParams())

    out = Path("out/test_baked.png")
    baked = transfer_texture(src, tgt, TransferParams(resolution=64, samples=8), out_path=out)
    assert baked.size[0] == 64
    assert out.exists() and out.stat().st_size > 500

    src_rgb, dst_rgb = surface_samples(src, tgt, img, baked, n=64, seed=3)
    score = psnr(src_rgb, dst_rgb)
    # floor chosen for 64px bake vs 256px source with nearest sampling; may be
    # raised with evidence, never lowered.
    assert score > 12.0, f"transfer PSNR too low: {score:.2f} dB"

    # baked image must be non-uniform (a black/flat bake means the EMIT rig failed)
    px = list(baked.pixels)
    n = len(px) // 4
    mean = sum(px[i * 4] for i in range(n)) / n
    var = sum((px[i * 4] - mean) ** 2 for i in range(n)) / n
    assert var > 0.005, f"baked image suspiciously flat (var={var:.5f})"

    # source material must be restored (Principled back on the output)
    out_node = next(
        node
        for node in src.data.materials[0].node_tree.nodes
        if node.bl_idname == "ShaderNodeOutputMaterial"
    )
    linked = out_node.inputs["Surface"].links[0].from_node
    assert linked.bl_idname == "ShaderNodeBsdfPrincipled", (
        f"EMIT rig not restored: {linked.bl_idname}"
    )
    print(f"OK bake (psnr={score:.1f} dB)")


main()
