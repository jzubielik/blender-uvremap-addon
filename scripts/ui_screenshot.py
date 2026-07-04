"""Automated UI screenshot — run inside Blender (full GUI on xvfb).

Usage (from repo root):
    env -u WAYLAND_DISPLAY -u WAYLAND_SOCKET \\
        xvfb-run -a -s "-screen 0 2560x1440x24" \\
        blender --factory-startup --window-geometry 0 0 2560 1440 \\
        --python scripts/ui_screenshot.py

Produces: renders/ui_panel.png

Requires host Blender + xvfb-run. The env -u stripping forces the X11
backend so Blender does not escape onto a live Wayland compositor.
"""

from __future__ import annotations

import os
import sys
import time

# ── repo root on sys.path ────────────────────────────────────────────────────
_REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _REPO_ROOT not in sys.path:
    sys.path.insert(0, _REPO_ROOT)

import bpy  # noqa: E402  (must come after sys.path tweak)

OUTPUT = os.path.join(_REPO_ROOT, "renders", "ui_panel.png")

# Suppress the splash screen before it has a chance to appear.
bpy.context.preferences.view.show_splash = False

_DEADLINE = time.time() + 150  # hard ceiling: bail after 2.5 min
_PHASE = [0]


def _find_view3d():
    """Return (area, ui_region) from the current screen, or (None, None)."""
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            ui_region = None
            for r in area.regions:
                if r.type == "UI":
                    ui_region = r
            return area, ui_region
    return None, None


def _frame_scene(area):
    """Frame-all in the 3-D viewport."""
    win_region = None
    for r in area.regions:
        if r.type == "WINDOW":
            win_region = r
            break
    if win_region is None:
        return
    with bpy.context.temp_override(area=area, region=win_region):
        bpy.ops.view3d.view_all()


def _take_screenshot():
    """Call screen.screenshot with a window context override."""
    window = bpy.context.window_manager.windows[0]
    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with bpy.context.temp_override(window=window):
        bpy.ops.screen.screenshot(filepath=OUTPUT)


def _timer():  # noqa: C901
    if time.time() > _DEADLINE:
        print("[ui_screenshot] TIMEOUT — quitting")
        bpy.ops.wm.quit_blender()
        return None

    phase = _PHASE[0]

    # ── Phase 0: register add-on, build demo scene, run transfer ─────────────
    if phase == 0:
        # Bump UI scale for legibility at 2560×1440
        bpy.context.preferences.view.ui_scale = 1.4

        # Register uvremap add-on (UV Remap tab must exist before setting
        # active_panel_category, otherwise the enum value is rejected).
        import uvremap_addon

        uvremap_addon.register()

        # Remove the default startup Cube so it doesn't clutter the outliner.
        cube = bpy.data.objects.get("Cube")
        if cube is not None:
            mesh = cube.data
            bpy.data.objects.remove(cube, do_unlink=True)
            if mesh and mesh.users == 0:
                bpy.data.meshes.remove(mesh)

        # ── build source: textured blob (subdiv 3) ───────────────────────────
        from uvremap_addon.core.asset import (
            assign_image_material,
            build_blob,
            make_test_texture,
        )
        from uvremap_addon.core.params import AssetParams, TransferParams
        from uvremap_addon.core.topo import decimate, duplicate_object, smart_unwrap

        source = build_blob(AssetParams(subdivisions=3, seed=7))
        image = make_test_texture("DemoTex", 256)
        assign_image_material(source, image)

        # ── build target: duplicate + decimate + re-unwrap ───────────────────
        target = duplicate_object(source, "BlobRetopo")
        decimate(target, 0.15)
        from uvremap_addon.core.params import UnwrapParams

        smart_unwrap(target, UnwrapParams())

        # Select source + target (target active) then run the operator.
        bpy.ops.object.select_all(action="DESELECT")
        source.select_set(True)
        target.select_set(True)
        bpy.context.view_layer.objects.active = target

        tp = TransferParams(resolution=256, samples=8)
        bpy.ops.uvremap.transfer(resolution=tp.resolution, samples=tp.samples)

        # Switch viewport to Material shading so the transferred texture is visible.
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                for space in area.spaces:
                    if space.type == "VIEW_3D":
                        space.shading.type = "MATERIAL"
                        space.region_3d.view_perspective = "PERSP"
                        break

        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=2)
        _PHASE[0] = 1
        return 1.0  # let the scene draw before opening sidebar

    # ── Phase 1: open sidebar ─────────────────────────────────────────────────
    if phase == 1:
        area, _ui_region = _find_view3d()
        if area is None:
            return 0.2

        for space in area.spaces:
            if space.type == "VIEW_3D":
                space.show_region_ui = True
                break

        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        _PHASE[0] = 2
        return 1.0  # let the sidebar initialise so active_panel_category
        #            becomes writable (it reads as UNSUPPORTED until then)

    # ── Phase 2: switch to UV Remap tab + frame scene ────────────────────────
    if phase == 2:
        area, ui_region = _find_view3d()
        if area is None:
            return 0.2

        if ui_region is not None and hasattr(ui_region, "active_panel_category"):
            try:
                ui_region.active_panel_category = "UV Remap"
                print(f"[ui_screenshot] Tab set → {ui_region.active_panel_category!r}")
            except (AttributeError, TypeError) as exc:
                # Graceful fallback: attribute read-only or enum missing.
                print(f"[ui_screenshot] active_panel_category not settable: {exc}")

        # Restore source+target selection so operator poll() passes (buttons stay active).
        source_obj = bpy.data.objects.get("Blob")
        target_obj = bpy.data.objects.get("BlobRetopo")
        bpy.ops.object.select_all(action="DESELECT")
        if source_obj:
            source_obj.select_set(True)
        if target_obj:
            target_obj.select_set(True)
        if target_obj:
            bpy.context.view_layer.objects.active = target_obj

        # Frame the scene.
        _frame_scene(area)

        bpy.ops.wm.redraw_timer(type="DRAW_WIN_SWAP", iterations=1)
        _PHASE[0] = 3
        return 2.0  # let the display fully settle before capture

    # ── Phase 3: screenshot + quit ────────────────────────────────────────────
    if phase == 3:
        try:
            _take_screenshot()
            print(f"[ui_screenshot] Saved → {OUTPUT}")
        except Exception as exc:
            print(f"[ui_screenshot] ERROR: {exc}")
        bpy.ops.wm.quit_blender()
        return None

    return None


bpy.app.timers.register(_timer, first_interval=0.5)
