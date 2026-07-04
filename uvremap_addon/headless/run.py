"""Headless entrypoint — the pipeline side of the dual-use core.

    blender --background --factory-startup --python-exit-code 1 \
        --python uvremap_addon/headless/run.py -- \
        --params examples/demo.json --out out [--blend out/scene.blend] [--gpu]

Exit codes: 0 ok, 1 unexpected error (via --python-exit-code), 2 bad params.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def _parse(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="uvremap-headless")
    parser.add_argument("--params", required=True, help="JSON parameter file")
    parser.add_argument("--out", default="out", help="output directory")
    parser.add_argument("--blend", help="save the built scene to this .blend path")
    parser.add_argument(
        "--gpu",
        action="store_true",
        help="render on GPU (oneAPI); the bake itself always runs on CPU",
    )
    return parser.parse_args(argv)


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    args = _parse(argv)

    import bpy

    from uvremap_addon.core.params import ParamsError, RemapParams
    from uvremap_addon.core.pipeline import run_remap

    try:
        params = RemapParams.from_json(Path(args.params))
    except (ParamsError, FileNotFoundError) as exc:
        print(f"[uvremap] invalid params: {exc}", file=sys.stderr)
        sys.exit(2)

    result = run_remap(params, Path(args.out), gpu=args.gpu)
    if args.blend:
        Path(args.blend).parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(args.blend).resolve()))
        print(f"[uvremap] saved blend: {args.blend}")
    print(f"[uvremap] done: {result['after']}")


if __name__ == "__main__":
    main()
