"""Neutral studio for the before/broken/after renders."""

from __future__ import annotations

from pathlib import Path

import bpy
from mathutils import Vector

from .params import RenderParams


def setup(
    scene: bpy.types.Scene, focus_obj: bpy.types.Object, render: RenderParams, gpu: bool = False
) -> None:
    corners = [focus_obj.matrix_world @ Vector(c) for c in focus_obj.bound_box]
    centre = sum(corners, Vector()) / 8.0
    span = max((max(c[i] for c in corners) - min(c[i] for c in corners)) for i in range(3))

    cam = bpy.data.cameras.new("Camera")
    cam.lens = 50.0
    cam_obj = bpy.data.objects.new("Camera", cam)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    cam_obj.location = centre + Vector((span * 1.9, -span * 1.9, span * 1.1))
    cam_obj.rotation_euler = (centre - cam_obj.location).to_track_quat("-Z", "Y").to_euler()

    for name, loc, energy in (("Key", (3, -2, 3), 800.0), ("Fill", (-3, -1, 1.5), 250.0)):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = energy
        light.size = 3.0
        light_obj = bpy.data.objects.new(name, light)
        light_obj.location = centre + Vector(loc)
        light_obj.rotation_euler = (centre - light_obj.location).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(light_obj)

    world = bpy.data.worlds.new("Studio")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.05, 0.05, 0.06, 1.0)
    scene.world = world

    scene.render.engine = "CYCLES"
    scene.cycles.samples = render.samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = render.resolution_x
    scene.render.resolution_y = render.resolution_y
    scene.view_settings.exposure = render.exposure
    scene.cycles.device = "CPU"
    if gpu:
        try:
            prefs = bpy.context.preferences.addons["cycles"].preferences
            prefs.compute_device_type = "ONEAPI"
            prefs.get_devices()
            for device in prefs.devices:
                device.use = True
            scene.cycles.device = "GPU"
        except Exception as exc:  # best-effort
            print(f"[uvremap] GPU unavailable ({exc}); falling back to CPU")


def render_to(path: Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.scene.render.filepath = str(path)
    bpy.context.scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return path
