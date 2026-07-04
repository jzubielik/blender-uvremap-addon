"""Procedural hero asset: organic blob + generated checker/hue test texture.

The texture is written directly into bpy image pixels so the repo carries no
image files, and the pattern (checker luminance × hue wheel) makes UV breakage
and repair obvious to the naked eye.
"""

from __future__ import annotations

import math

import bmesh
import bpy
from mathutils import Vector, noise

from .params import AssetParams, UnwrapParams
from .topo import smart_unwrap


def build_blob(params: AssetParams) -> bpy.types.Object:
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=params.subdivisions, radius=0.8)
    off = Vector((params.seed * 12.9, params.seed * 7.31, params.seed * 3.17))
    for v in bm.verts:
        n = noise.fractal((v.co + off) * params.noise_scale, 1.0, 2.0, 4)
        v.co += v.normal * (n * params.noise_strength)
    mesh = bpy.data.meshes.new("Blob")
    bm.to_mesh(mesh)
    bm.free()
    mesh.polygons.foreach_set("use_smooth", [True] * len(mesh.polygons))
    mesh.update()
    obj = bpy.data.objects.new("Blob", mesh)
    bpy.context.scene.collection.objects.link(obj)
    smart_unwrap(obj, UnwrapParams())
    return obj


def make_test_texture(name: str, size: int) -> bpy.types.Image:
    img = bpy.data.images.new(name, size, size, alpha=False)
    px = [0.0] * (size * size * 4)
    cells = 16
    for y in range(size):
        v = y / size
        for x in range(size):
            u = x / size
            hue = (math.atan2(v - 0.5, u - 0.5) / (2 * math.pi)) % 1.0
            r, g, b = _hsv_to_rgb(hue, 0.85, 1.0)
            dark = ((x * cells // size) + (y * cells // size)) % 2 == 0
            f = 0.45 if dark else 1.0
            i = (y * size + x) * 4
            px[i] = r * f
            px[i + 1] = g * f
            px[i + 2] = b * f
            px[i + 3] = 1.0
    img.pixels.foreach_set(px)
    img.pack()
    return img


def _hsv_to_rgb(h: float, s: float, v: float) -> tuple[float, float, float]:
    i = int(h * 6.0) % 6
    f = h * 6.0 - int(h * 6.0)
    p, q, t = v * (1 - s), v * (1 - f * s), v * (1 - (1 - f) * s)
    return [(v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q)][i]


def assign_image_material(
    obj: bpy.types.Object, image: bpy.types.Image, name: str = "SourceTex"
) -> bpy.types.Material:
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.location = (-300, 300)
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    return mat
