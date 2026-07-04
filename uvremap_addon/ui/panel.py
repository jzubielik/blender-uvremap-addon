"""N-sidebar panel (View3D ▸ N ▸ UV Remap)."""

from __future__ import annotations

import bpy


class UVREMAP_PT_panel(bpy.types.Panel):
    bl_label = "UV Remap"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "UV Remap"

    def draw(self, context):
        layout = self.layout
        layout.label(text="Select textured source + retopo target (active)")
        layout.operator("uvremap.transfer", icon="UV_DATA")
        layout.label(text="Tweak resolution/margin in the F9 panel", icon="INFO")
