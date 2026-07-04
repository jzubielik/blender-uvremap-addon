# blender-uvremap-addon

Texture rescue after retopology, with a **dual-use core**: the same bake engine
drives an interactive operator and a headless, JSON-parameterized pipeline.
Decimation and re-unwrapping destroy the mapping between a mesh and its texture —
this add-on bakes the texture from the original mesh onto the new topology
(selected-to-active, Cycles, EMIT-routed so lighting can't pollute the result).

| before (source, 20480 tris) | broken (decimated + re-unwrapped, 1228 tris) | after (baked transfer, PSNR 20.3 dB) |
|---|---|---|
| ![](renders/before.png) | ![](renders/broken.png) | ![](renders/after.png) |

The transferred texture itself: [`renders/baked_texture.png`](renders/baked_texture.png)

*Everything is generated in code: the organic test mesh, the checker/hue-wheel
texture (chosen so UV breakage is obvious), the decimation, the unwrap, and the
bake. The repo contains no image or model files.*

## How it works

    UI operator (artist)  ──┐
                            ├──► TransferParams ──► core/bake.py (EMIT rig → selected-to-active bake)
    JSON file (pipeline) ───┘            ▲
    core/uvmetrics.py — pure Python: UV coverage/overlap metrics + PSNR,
    pytest-tested without Blender; the pipeline asserts transfer quality (PSNR)
    on every CI run.

## Add-on

![ui](renders/ui_panel.png)

    make zip   # → dist/uvremap_addon.zip; install via Edit ▸ Preferences ▸ Add-ons

Select the textured source and the retopologized target (target active), hit
**Transfer Texture**, tune resolution/margin/samples live in the F9 panel.

## Headless / pipeline

    make docker-build
    make pipeline PARAMS=examples/demo.json OUT=out

Runs the full break-and-fix demo in the pinned-Blender container: build asset →
render *before* → decimate + smart-unwrap → render *broken* → bake transfer →
render *after* → export glTF, printing the measured PSNR. `--gpu` renders on
oneAPI; the bake stays on CPU for deterministic PSNR. `--blend out/scene.blend`
saves the scene for inspection.

## Tests & CI

    make ci        # build image → lint → pytest (params + UV/PSNR math) →
                   # bpy suites (asset/topo/bake/pipeline/addon) → pipeline smoke
    make test      # pure-Python suites only
    make bpy-test  # Blender suites only
CI runs the identical sequence on a pinned Blender 5.1.2 image; the smoke
pipeline asserts PSNR > 12 dB on a 64 px bake — the transfer is verified, not
just executed.
