# blender-uvremap-addon — headless demo image, Blender pinned to 5.1.2.
FROM python:3.12-slim AS base

ARG BLENDER_VERSION=5.1.2
ARG BLENDER_MAJOR=5.1
ARG BLENDER_URL=https://download.blender.org/release/Blender${BLENDER_MAJOR}/blender-${BLENDER_VERSION}-linux-x64.tar.xz

RUN apt-get update && apt-get install -y --no-install-recommends \
        curl xz-utils \
        libx11-6 libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 \
        libxkbcommon0 libsm6 libice6 \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL "${BLENDER_URL}" -o /tmp/blender.tar.xz \
    && mkdir -p /opt/blender \
    && tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 \
    && rm /tmp/blender.tar.xz \
    && ln -s /opt/blender/blender /usr/local/bin/blender \
    && blender --background --version

WORKDIR /app
COPY requirements-dev.txt /app/requirements-dev.txt
RUN pip install --no-cache-dir -r requirements-dev.txt

COPY . /app

ENTRYPOINT ["blender", "--background", "--factory-startup", "--python-exit-code", "1", \
            "--python", "uvremap_addon/headless/run.py", "--"]
CMD ["--params", "examples/ci_smoke.json", "--out", "out"]
