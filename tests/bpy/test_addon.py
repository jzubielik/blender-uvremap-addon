"""Run inside Blender: make bpy-one FILE=tests/bpy/test_addon.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy  # noqa: E402

import uvremap_addon  # noqa: E402
from uvremap_addon.core.asset import assign_image_material, build_blob, make_test_texture  # noqa: E402
from uvremap_addon.core.params import AssetParams, UnwrapParams  # noqa: E402
from uvremap_addon.core.topo import decimate, duplicate_object, smart_unwrap  # noqa: E402


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    uvremap_addon.register()
    try:
        src = build_blob(AssetParams(subdivisions=3, texture_size=128, seed=5))
        img = make_test_texture("SourceTex", 128)
        assign_image_material(src, img)
        tgt = duplicate_object(src, "BlobLow")
        decimate(tgt, 0.15)
        smart_unwrap(tgt, UnwrapParams())

        bpy.ops.object.select_all(action="DESELECT")
        src.select_set(True)
        tgt.select_set(True)
        bpy.context.view_layer.objects.active = tgt

        result = bpy.ops.uvremap.transfer(resolution=64, samples=8)
        assert result == {"FINISHED"}, f"operator returned {result}"
        mat = tgt.data.materials[0]
        tex = next(n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeTexImage")
        assert tex.image is not None and tex.image.size[0] == 64

        # poll: single selection must disable the operator
        bpy.ops.object.select_all(action="DESELECT")
        tgt.select_set(True)
        bpy.context.view_layer.objects.active = tgt
        assert not bpy.ops.uvremap.transfer.poll()

        # source without texture -> CANCELLED with report (operator reports ERROR,
        # which raises RuntimeError in script context)
        bare = duplicate_object(tgt, "Bare")
        bare.data.materials.clear()
        bpy.ops.object.select_all(action="DESELECT")
        bare.select_set(True)
        tgt.select_set(True)
        bpy.context.view_layer.objects.active = tgt
        try:
            result = bpy.ops.uvremap.transfer(resolution=64, samples=8)
            assert False, "Expected RuntimeError from operator ERROR report"
        except RuntimeError as e:
            assert "no material with an image texture" in str(e)
    finally:
        uvremap_addon.unregister()
    print("OK addon")


main()
