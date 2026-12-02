"""Software-only tests for the guarded Pixel physical bench configuration."""

import copy
import json
from pathlib import Path
import subprocess
import sys

import pytest

# Allow direct source checkout tests as well as installed colcon tests.
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pixel_robstride_config.bench import (  # noqa: E402
    BenchError, check_can_interface, load_bench_config, xacro_arguments,
)


def valid_config():
    # These are synthetic values for software tests only, NOT physical recommendations.
    return {
        "approved_for_hardware": True,
        "reviewed_by": "Test engineer",
        "model": "RS03", "can_id": 3, "direction": -1,
        "kp": 1.0, "kd": 0.1, "gear_ratio": 1.0, "position_offset": 0.0,
        "limits": {"position_min": -0.1, "position_max": 0.1,
                   "velocity_abs": 0.2, "effort_abs": 0.5},
        "checks": {k: True for k in (
            "motor_secured", "power_supply_checked", "can_wiring_and_termination_checked",
            "motor_protocol_and_id_checked", "mechanical_limits_reviewed",
            "emergency_power_cutoff_ready", "supervisor_present",
        )},
    }


def test_valid_reviewed_configuration(tmp_path):
    import yaml
    path = tmp_path / "bench.yaml"
    path.write_text(yaml.safe_dump(valid_config()))
    actual = load_bench_config(path)
    args = xacro_arguments(actual)
    assert args["can_id"] == 3
    assert args["velocity_min"] == -0.2
    assert args["effort_max"] == 0.5


@pytest.mark.parametrize("field,value", [
    ("model", "EL05"), ("can_id", 256), ("kp", None), ("direction", 0),
    ("approved_for_hardware", False), ("reviewed_by", ""),
])
def test_unsafe_configuration_rejected(tmp_path, field, value):
    import yaml
    config = valid_config()
    config[field] = value
    path = tmp_path / "bench.yaml"
    path.write_text(yaml.safe_dump(config))
    with pytest.raises(BenchError):
        load_bench_config(path)


def test_missing_check_rejected(tmp_path):
    import yaml
    config = valid_config()
    config["checks"]["supervisor_present"] = False
    path = tmp_path / "bench.yaml"
    path.write_text(yaml.safe_dump(config))
    with pytest.raises(BenchError, match="supervisor_present"):
        load_bench_config(path)


def test_unbounded_limits_rejected(tmp_path):
    import yaml
    config = valid_config()
    config["limits"]["position_max"] = None
    path = tmp_path / "bench.yaml"
    path.write_text(yaml.safe_dump(config))
    with pytest.raises(BenchError):
        load_bench_config(path)


def test_virtual_can_rejected(monkeypatch):
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 0, json.dumps([
            {"flags": ["UP"], "linkinfo": {"info_kind": "vcan"}}
        ]), "")
    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(BenchError, match="physical SocketCAN"):
        check_can_interface("vcan0")


def test_wrong_bitrate_rejected(monkeypatch):
    def fake_run(*args, **kwargs):
        return subprocess.CompletedProcess(args[0], 0, json.dumps([
            {"flags": ["UP"], "linkinfo": {"info_kind": "can",
                "info_data": {"bittiming": {"bitrate": 500000}}}}
        ]), "")
    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(BenchError, match="1000000"):
        check_can_interface("can0")


def test_xacro_files_expose_bounded_hardware_arguments():
    for model in ("rs03", "rs04"):
        file = Path(__file__).resolve().parents[1] / "description" / f"pixel_{model}.urdf.xacro"
        src = file.read_text()
        for field in ("position_min", "position_max", "velocity_min", "velocity_max",
                      "effort_min", "effort_max", "kp", "kd", "can_id"):
            assert f'$(arg {field})' in src


@pytest.mark.parametrize("model", ["RS03", "RS04"])
def test_parameterized_pixel_xacro_renders_with_explicit_limits(model):
    """Run a real xacro invocation in ROS CI; skip outside a ROS installation."""
    import shutil
    from pixel_robstride_config.bench import render_motor_description

    if shutil.which("xacro") is None:
        pytest.skip("xacro requires the ROS 2 development environment")
    import xml.etree.ElementTree as ET

    config = valid_config()
    config["model"] = model
    package_root = Path(__file__).resolve().parents[1]
    xml = render_motor_description(package_root, config)
    root = ET.fromstring(xml)
    expected_joint = f"pixel_{model.lower()}_joint"
    joint = root.find(f"./ros2_control/joint[@name='{expected_joint}']")
    assert joint is not None
    data = {p.get("name"): (p.text or "").strip() for p in joint.findall("param")}
    assert data["model"] == model
    assert data["can_id"] == "3"
    assert data["command_position_min"] == "-0.1"
    assert data["command_position_max"] == "0.1"
    assert data["command_velocity_min"] == "-0.2"
    assert data["command_effort_max"] == "0.5"
