"""UV Remap — texture transfer to new topology, with a dual-use core.

The same `core/` functions drive the interactive operator and the headless
pipeline (`headless/run.py`). `bpy` is imported lazily so `core.params` and
`core.uvmetrics` stay importable (and pytest-testable) outside Blender.
"""

from __future__ import annotations

bl_info = {
    "name": "UV Remap",
    "author": "jz",
    "version": (1, 0, 0),
    "blender": (5, 1, 0),
    "location": "View3D ▸ Sidebar (N) ▸ UV Remap",
    "description": "Transfer a texture from a source mesh to a re-topologized target via bake.",
    "category": "Object",
}


def register() -> None:
    from .ui import registration

    registration.register()


def unregister() -> None:
    from .ui import registration

    registration.unregister()
