"""Pure-Python tests for the parameter model — no bpy required."""

import json

import pytest

from uvremap_addon.core.params import (
    AssetParams,
    ParamsError,
    RemapParams,
    TransferParams,
    UnwrapParams,
)


def test_defaults_are_valid():
    p = RemapParams()
    p.validate()
    assert p.transfer.resolution >= 16 and 0 < p.pipeline.decimate_ratio < 1


def test_json_roundtrip(tmp_path):
    p = RemapParams()
    path = tmp_path / "p.json"
    path.write_text(json.dumps(p.to_dict()))
    assert RemapParams.from_json(path) == p


def test_partial_dict_keeps_per_field_defaults():
    p = RemapParams.from_dict({"transfer": {"resolution": 512}})
    assert p.transfer.resolution == 512
    assert p.transfer.margin_px == RemapParams().transfer.margin_px
    assert p.asset == RemapParams().asset


def test_unknown_key_raises_with_key_name():
    with pytest.raises(ParamsError, match="resolutoin"):
        RemapParams.from_dict({"transfer": {"resolutoin": 512}})


def test_unknown_top_level_key_raises():
    with pytest.raises(ParamsError, match="transferz"):
        RemapParams.from_dict({"transferz": {}})


def test_malformed_json_raises_params_error(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text("{oops")
    with pytest.raises(ParamsError, match="not valid JSON"):
        RemapParams.from_json(path)


def test_asset_validation():
    with pytest.raises(ParamsError, match="asset.subdivisions"):
        AssetParams(subdivisions=0).validate("asset")
    with pytest.raises(ParamsError, match="asset.texture_size"):
        AssetParams(texture_size=8).validate("asset")


def test_unwrap_validation():
    with pytest.raises(ParamsError, match="unwrap.angle_limit_deg"):
        UnwrapParams(angle_limit_deg=0.0).validate("unwrap")


def test_transfer_validation():
    with pytest.raises(ParamsError, match="transfer.resolution"):
        TransferParams(resolution=8).validate("transfer")
    with pytest.raises(ParamsError, match="transfer.margin_px"):
        TransferParams(margin_px=-1).validate("transfer")


def test_pipeline_ratio_bounds():
    with pytest.raises(ParamsError, match="pipeline.decimate_ratio"):
        RemapParams.from_dict({"pipeline": {"decimate_ratio": 1.5}})
