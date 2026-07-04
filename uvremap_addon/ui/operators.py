"""The transfer operator — thin wrapper over core.bake with F9 redo props."""

from __future__ import annotations

import bpy
from bpy.props import FloatProperty, IntProperty

from ..core.asset import assign_image_material
from ..core.bake import transfer_texture
from ..core.params import ParamsError, TransferParams


class UVREMAP_OT_transfer(bpy.types.Operator):
    """Bake the selected object's texture onto the active object's UV layout"""

    bl_idname = "uvremap.transfer"
    bl_label = "Transfer Texture"
    bl_options = {"REGISTER", "UNDO"}

    resolution: IntProperty(name="Resolution", default=1024, min=16, max=8192)
    margin_px: IntProperty(name="Margin (px)", default=8, min=0, max=64)
    samples: IntProperty(name="Samples", default=16, min=1, max=256)
    extrusion: FloatProperty(name="Extrusion", default=0.10, min=0.0, subtype="DISTANCE")

    @classmethod
    def poll(cls, context):
        return (
            context.mode == "OBJECT"
            and len(context.selected_objects) == 2
            and context.active_object in context.selected_objects
            and all(o.type == "MESH" for o in context.selected_objects)
        )

    def execute(self, context):
        try:
            target = context.active_object
            source = next(o for o in context.selected_objects if o != target)
            params = TransferParams(
                resolution=self.resolution,
                margin_px=self.margin_px,
                samples=self.samples,
                extrusion=self.extrusion,
            )
            params.validate("transfer")
            baked = transfer_texture(source, target, params)
            assign_image_material(target, baked, name="RemappedTex")
            self.report({"INFO"}, f"Baked {self.resolution}px texture onto '{target.name}'")
            return {"FINISHED"}
        except ParamsError as exc:
            self.report({"ERROR"}, str(exc))
            return {"CANCELLED"}
