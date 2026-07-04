"""Topology operations: smart unwrap + UV extraction (decimate in this module too)."""

from __future__ import annotations

import math

import bpy

from .params import UnwrapParams


def _activate(obj: bpy.types.Object) -> None:
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def smart_unwrap(obj: bpy.types.Object, params: UnwrapParams) -> None:
    _activate(obj)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(
        angle_limit=math.radians(params.angle_limit_deg),
        island_margin=params.island_margin,
    )
    bpy.ops.object.mode_set(mode="OBJECT")


def uv_triangles(obj: bpy.types.Object) -> list[tuple]:
    mesh = obj.data
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active.data
    return [
        tuple((uv[loop].uv.x, uv[loop].uv.y) for loop in tri.loops) for tri in mesh.loop_triangles
    ]


def duplicate_object(obj: bpy.types.Object, name: str) -> bpy.types.Object:
    copy = obj.copy()
    copy.data = obj.data.copy()
    copy.name = name
    bpy.context.scene.collection.objects.link(copy)
    return copy


def decimate(obj: bpy.types.Object, ratio: float) -> None:
    _activate(obj)
    mod = obj.modifiers.new("Decimate", "DECIMATE")
    mod.ratio = ratio
    bpy.ops.object.modifier_apply(modifier=mod.name)
