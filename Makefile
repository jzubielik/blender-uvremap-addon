IMAGE = blender-uvremap-addon
DOCKER_RUN = docker run --rm -v $(PWD):/app -w /app

PARAMS = examples/demo.json
OUT = out

.PHONY: docker-build format lint test bpy-one bpy-test pipeline smoke ci zip ui-shot

docker-build:
	docker build -t $(IMAGE) .

format:
	$(DOCKER_RUN) --entrypoint ruff $(IMAGE) format uvremap_addon tests scripts

lint:
	$(DOCKER_RUN) --entrypoint ruff $(IMAGE) format --check uvremap_addon tests scripts
	$(DOCKER_RUN) --entrypoint ruff $(IMAGE) check uvremap_addon tests scripts

test:
	$(DOCKER_RUN) --entrypoint python3 $(IMAGE) -m pytest -q

bpy-one:
	$(DOCKER_RUN) --entrypoint blender $(IMAGE) --background --factory-startup \
	  --python-exit-code 1 --python $(FILE)

bpy-test:
	$(DOCKER_RUN) --entrypoint bash $(IMAGE) -c \
	  'for f in tests/bpy/test_*.py; do \
	     blender --background --factory-startup --python-exit-code 1 --python $$f || exit 1; \
	   done'

pipeline:
	$(DOCKER_RUN) --entrypoint blender $(IMAGE) --background --factory-startup \
	  --python-exit-code 1 --python uvremap_addon/headless/run.py -- \
	  --params $(PARAMS) --out $(OUT)

smoke:
	$(MAKE) pipeline PARAMS=examples/ci_smoke.json OUT=out

ci: docker-build lint test bpy-test smoke

zip:
	mkdir -p dist && zip -r dist/uvremap_addon.zip uvremap_addon -x "*/__pycache__/*"

# Host Blender + xvfb (not Docker). env -u strips Wayland so the window
# opens on the virtual display, never on the user's desktop.
ui-shot:
	env -u WAYLAND_DISPLAY -u WAYLAND_SOCKET \
	  xvfb-run -a -s "-screen 0 2560x1440x24" \
	  blender --factory-startup --window-geometry 0 0 2560 1440 \
	  --python scripts/ui_screenshot.py
