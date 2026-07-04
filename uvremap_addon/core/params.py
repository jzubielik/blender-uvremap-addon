"""Parameter model — one source of truth for defaults and validation.

Pure Python (no bpy). Partial dicts merge over per-field default INSTANCES
via dataclasses.replace (unknown keys rejected at both levels).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field, fields, replace
from pathlib import Path


class ParamsError(ValueError):
    """A parameter file or value is invalid (message is user-readable)."""


@dataclass(frozen=True)
class AssetParams:
    subdivisions: int = 5  # icosphere subdivisions (~20k tris at 5)
    noise_scale: float = 1.6  # fBm frequency on the blob surface
    noise_strength: float = 0.35
    seed: int = 7
    texture_size: int = 1024  # generated checker+hue test texture

    def validate(self, name: str) -> None:
        if not 1 <= self.subdivisions <= 7:
            raise ParamsError(f"{name}.subdivisions must be in [1, 7], got {self.subdivisions}")
        if self.noise_scale <= 0:
            raise ParamsError(f"{name}.noise_scale must be > 0, got {self.noise_scale}")
        if self.noise_strength < 0:
            raise ParamsError(f"{name}.noise_strength must be >= 0, got {self.noise_strength}")
        if self.texture_size < 16:
            raise ParamsError(f"{name}.texture_size must be >= 16, got {self.texture_size}")


@dataclass(frozen=True)
class UnwrapParams:
    angle_limit_deg: float = 66.0
    island_margin: float = 0.003

    def validate(self, name: str) -> None:
        if not 0 < self.angle_limit_deg <= 89:
            raise ParamsError(
                f"{name}.angle_limit_deg must be in (0, 89], got {self.angle_limit_deg}"
            )
        if not 0 <= self.island_margin < 1:
            raise ParamsError(f"{name}.island_margin must be in [0, 1), got {self.island_margin}")


@dataclass(frozen=True)
class PipelineParams:
    decimate_ratio: float = 0.06

    def validate(self, name: str) -> None:
        if not 0 < self.decimate_ratio < 1:
            raise ParamsError(f"{name}.decimate_ratio must be in (0, 1), got {self.decimate_ratio}")


@dataclass(frozen=True)
class TransferParams:
    resolution: int = 1024
    margin_px: int = 8
    samples: int = 16
    extrusion: float = 0.10  # raised from 0.02: decimated mesh at ratio 0.15 deviates > 0.02 units

    def validate(self, name: str) -> None:
        if self.resolution < 16:
            raise ParamsError(f"{name}.resolution must be >= 16, got {self.resolution}")
        if self.margin_px < 0:
            raise ParamsError(f"{name}.margin_px must be >= 0, got {self.margin_px}")
        if self.samples < 1:
            raise ParamsError(f"{name}.samples must be >= 1, got {self.samples}")
        if self.extrusion < 0:
            raise ParamsError(f"{name}.extrusion must be >= 0, got {self.extrusion}")


@dataclass(frozen=True)
class RenderParams:
    resolution_x: int = 1280
    resolution_y: int = 960
    samples: int = 64
    exposure: float = 0.0

    def validate(self) -> None:
        if self.resolution_x < 16 or self.resolution_y < 16:
            raise ParamsError("render.resolution_x/y must be >= 16")
        if self.samples < 1:
            raise ParamsError(f"render.samples must be >= 1, got {self.samples}")


@dataclass(frozen=True)
class RemapParams:
    asset: AssetParams = field(default_factory=AssetParams)
    unwrap: UnwrapParams = field(default_factory=UnwrapParams)
    pipeline: PipelineParams = field(default_factory=PipelineParams)
    transfer: TransferParams = field(default_factory=TransferParams)
    render: RenderParams = field(default_factory=RenderParams)

    def validate(self) -> None:
        self.asset.validate("asset")
        self.unwrap.validate("unwrap")
        self.pipeline.validate("pipeline")
        self.transfer.validate("transfer")
        self.render.validate()

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "RemapParams":
        base = cls()
        _reject_unknown(data, {f.name for f in fields(cls)}, "params")
        kwargs: dict = {}
        for key, value in data.items():
            default_inst = getattr(base, key)
            _reject_unknown(value, set(default_inst.__dataclass_fields__), key)
            kwargs[key] = replace(default_inst, **value)
        params = replace(base, **kwargs)
        params.validate()
        return params

    @classmethod
    def from_json(cls, path: Path) -> "RemapParams":
        try:
            data = json.loads(Path(path).read_text())
        except json.JSONDecodeError as exc:
            raise ParamsError(f"{path} is not valid JSON: {exc}") from exc
        return cls.from_dict(data)


def _reject_unknown(data: dict, known: set[str], where: str) -> None:
    unknown = sorted(set(data) - known)
    if unknown:
        raise ParamsError(f"unknown key(s) {unknown} in '{where}' (known: {sorted(known)})")
