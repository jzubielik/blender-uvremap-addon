"""The break-and-fix pipeline: asset → decimate → unwrap → bake → evidence."""

from __future__ import annotations

from pathlib import Path

import bpy

from .asset import assign_image_material, build_blob, make_test_texture
from .bake import surface_samples, transfer_texture
from .params import RemapParams
from .studio import render_to, setup
from .topo import decimate, duplicate_object, smart_unwrap
from .uvmetrics import psnr


def run_remap(params: RemapParams, out_dir: Path, gpu: bool = False) -> dict:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)

    source = build_blob(params.asset)
    image = make_test_texture("SourceTex", params.asset.texture_size)
    assign_image_material(source, image)
    setup(bpy.context.scene, source, params.render, gpu=gpu)
    before = render_to(out_dir / "before.png")

    target = duplicate_object(source, "BlobRetopo")
    decimate(target, params.pipeline.decimate_ratio)
    smart_unwrap(target, params.unwrap)
    assign_image_material(target, image, name="BrokenTex")  # old texture, new UVs
    source.hide_render = True
    broken = render_to(out_dir / "broken.png")

    source.hide_render = False  # bake needs the source
    baked = transfer_texture(
        source, target, params.transfer, out_path=out_dir / "baked_texture.png"
    )
    source.hide_render = True
    assign_image_material(target, baked, name="RemappedTex")
    after = render_to(out_dir / "after.png")

    # n=None: sample every triangle (deterministic, full coverage) — the PSNR
    # gate must be reproducible, so no random subset.
    src_rgb, dst_rgb = surface_samples(source, target, image, baked)
    score = psnr(src_rgb, dst_rgb)

    gltf = out_dir / "remapped.glb"
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.export_scene.gltf(filepath=str(gltf), export_format="GLB", use_selection=True)

    print(
        f"[uvremap] psnr={score:.1f} dB, tris {len(source.data.polygons)}"
        f" -> {len(target.data.polygons)}"
    )
    return {
        "before": str(before),
        "broken": str(broken),
        "after": str(after),
        "texture": str(out_dir / "baked_texture.png"),
        "gltf": str(gltf),
        "psnr": score,
        "src_tris": len(source.data.polygons),
        "dst_tris": len(target.data.polygons),
    }
