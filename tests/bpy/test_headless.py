"""Run inside Blender: make bpy-one FILE=tests/bpy/test_headless.py"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

import bpy  # noqa: E402

from uvremap_addon.core.params import RemapParams  # noqa: E402
from uvremap_addon.core.pipeline import run_remap  # noqa: E402


def main():
    params = RemapParams.from_json(Path("examples/ci_smoke.json"))
    result = run_remap(params, Path("out/smoketest"))

    for key in ("before", "broken", "after", "texture", "gltf"):
        p = Path(result[key])
        assert p.exists() and p.stat().st_size > 500, f"{key} missing/empty: {p}"
    assert result["psnr"] > 12.0, f"pipeline PSNR too low: {result['psnr']:.2f}"
    assert result["dst_tris"] < result["src_tris"] * 0.25
    assert bpy.context.scene.camera is not None
    print(f"OK headless (psnr={result['psnr']:.1f} dB)")


main()
