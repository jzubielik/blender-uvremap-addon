"""The bake engine: selected-to-active texture transfer via the EMIT trick.

Generalizes the production remap technique: route the source's Base Color
image through an Emission shader for the bake pass (so lighting can't pollute
the result), bake EMIT onto the target's new UV layout, restore the source
material afterwards (try/finally).
"""

from __future__ import annotations

from pathlib import Path

import bpy
from mathutils import Vector

from .params import ParamsError, TransferParams

RGB = tuple[float, float, float]


def transfer_texture(
    source: bpy.types.Object,
    target: bpy.types.Object,
    params: TransferParams,
    out_path: Path | None = None,
) -> bpy.types.Image:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = params.samples
    saved_device = scene.cycles.device
    scene.cycles.device = (
        "CPU"  # bake on CPU: deterministic PSNR across machines; renders may use GPU
    )

    # Validate/rig the source FIRST: if it has no image texture we raise before
    # touching the target's material (no side effects on a CANCELLED operator).
    emit_rig = _rig_source_for_emit(source)
    baked = bpy.data.images.new("BakedTransfer", params.resolution, params.resolution, alpha=False)
    _attach_bake_target(target, baked)
    try:
        bpy.ops.object.select_all(action="DESELECT")
        source.select_set(True)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        bpy.ops.object.bake(
            type="EMIT",
            use_selected_to_active=True,
            cage_extrusion=params.extrusion,
            margin=params.margin_px,
        )
    finally:
        _restore_source(source, emit_rig)
        scene.cycles.device = saved_device

    if out_path is not None:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        baked.filepath_raw = str(out_path)
        baked.file_format = "PNG"
        baked.save()
    return baked


def _attach_bake_target(target: bpy.types.Object, image: bpy.types.Image) -> None:
    mat = bpy.data.materials.new("BakeTarget")
    mat.use_nodes = True
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.location = (-300, 300)
    # Do NOT link tex to Principled BSDF — that causes a circular dependency
    # warning ("Circular dependency for image …") and may degrade bake quality.
    # The bake destination is determined solely by the ACTIVE ImageTexture node.
    nt.nodes.active = tex  # the ACTIVE image node is the bake destination
    target.data.materials.clear()
    target.data.materials.append(mat)


def _rig_source_for_emit(source: bpy.types.Object):
    if not source.data.materials or source.data.materials[0] is None:
        raise ParamsError(f"source '{source.name}' has no material with an image texture")
    nt = source.data.materials[0].node_tree
    img_node = next((n for n in nt.nodes if n.bl_idname == "ShaderNodeTexImage"), None)
    if img_node is None or img_node.image is None:
        raise ParamsError(f"source '{source.name}' material has no image texture node")
    out_node = next(n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputMaterial")
    surface_links = out_node.inputs["Surface"].links
    if not surface_links:
        raise ParamsError(f"source '{source.name}' material output has no linked shader")
    original_from_socket = surface_links[0].from_socket
    emit = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(img_node.outputs["Color"], emit.inputs["Color"])
    nt.links.new(emit.outputs["Emission"], out_node.inputs["Surface"])
    return nt, out_node, original_from_socket, emit


def _restore_source(source: bpy.types.Object, rig) -> None:
    nt, out_node, original_from_socket, emit = rig
    nt.links.new(original_from_socket, out_node.inputs["Surface"])
    nt.nodes.remove(emit)


def surface_samples(
    source: bpy.types.Object,
    target: bpy.types.Object,
    source_image: bpy.types.Image,
    baked_image: bpy.types.Image,
    n: int | None = None,
    seed: int = 3,
) -> tuple[list[RGB], list[RGB]]:
    """Sample corresponding pixels from source and baked images for PSNR comparison.

    Deterministic by construction: samples every target triangle centroid in a
    fixed order (no random draws), so the PSNR is reproducible across runs — a
    quality gate must not have variance of its own. Random sampling of a small
    subset (previously n=64) gave a PSNR spread of up to ~20 dB for identical
    inputs, which is larger than the regressions the gate is meant to catch.

    ``n`` optionally caps the number of triangles sampled (first ``n`` in mesh
    order); ``None`` samples all of them. ``seed`` is accepted for backward
    compatibility but ignored — the sampling is no longer random.

    Assumption: source and target are expected to share the same transform
    (the pipeline duplicates in place).
    """
    del seed  # sampling is deterministic; kept in the signature for compatibility
    target.data.calc_loop_triangles()
    source.data.calc_loop_triangles()
    t_uv = target.data.uv_layers.active.data
    s_uv = source.data.uv_layers.active.data

    src_px = list(source_image.pixels)
    dst_px = list(baked_image.pixels)
    sw, sh = source_image.size
    dw, dh = baked_image.size

    tris = list(target.data.loop_triangles)
    if n is not None:
        tris = tris[:n]
    src_out: list[RGB] = []
    dst_out: list[RGB] = []
    for tri in tris:
        centre = sum((target.data.vertices[v].co for v in tri.vertices), Vector()) / 3.0
        uv_t = [t_uv[loop].uv for loop in tri.loops]
        uv_mean = (
            (uv_t[0].x + uv_t[1].x + uv_t[2].x) / 3.0,
            (uv_t[0].y + uv_t[1].y + uv_t[2].y) / 3.0,
        )
        dst_out.append(_sample_image(dst_px, dw, dh, uv_mean))

        ok, loc, _normal, face_index = source.closest_point_on_mesh(centre)
        assert ok, "closest_point_on_mesh failed"
        poly = source.data.polygons[face_index]
        verts = [source.data.vertices[v].co for v in poly.vertices[:3]]
        w = _barycentric(loc, *verts)
        loops = list(poly.loop_indices)[:3]
        u = sum(wi * s_uv[li].uv.x for wi, li in zip(w, loops))
        v = sum(wi * s_uv[li].uv.y for wi, li in zip(w, loops))
        src_out.append(_sample_image(src_px, sw, sh, (u, v)))
    return src_out, dst_out


def _barycentric(p: Vector, a: Vector, b: Vector, c: Vector) -> tuple[float, float, float]:
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
    d20, d21 = v2.dot(v0), v2.dot(v1)
    denom = d00 * d11 - d01 * d01
    if abs(denom) < 1e-12:
        return (1.0, 0.0, 0.0)
    v = (d11 * d20 - d01 * d21) / denom
    w = (d00 * d21 - d01 * d20) / denom
    return (1.0 - v - w, v, w)


def _sample_image(pixels: list[float], width: int, height: int, uv) -> RGB:
    x = min(width - 1, max(0, int(uv[0] * width)))
    y = min(height - 1, max(0, int(uv[1] * height)))
    i = (y * width + x) * 4
    return (pixels[i], pixels[i + 1], pixels[i + 2])
