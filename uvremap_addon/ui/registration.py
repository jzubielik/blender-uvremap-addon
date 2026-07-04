"""register()/unregister() for all UI classes (called by the package root)."""

from __future__ import annotations

import bpy

from .operators import UVREMAP_OT_transfer
from .panel import UVREMAP_PT_panel

_CLASSES = (UVREMAP_OT_transfer, UVREMAP_PT_panel)


def register() -> None:
    for cls in _CLASSES:
        bpy.utils.register_class(cls)


def unregister() -> None:
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
