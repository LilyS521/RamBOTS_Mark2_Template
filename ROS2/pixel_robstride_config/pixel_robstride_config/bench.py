"""Validate a single-motor bench plan before any physical motor is powered.

This is a configuration and Linux-interface sanity check, not a safety interlock.
Only appropriate hardware, verified wiring, and physical emergency-stop procedures
can provide physical safety.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

import yaml


class BenchError(ValueError):
    """An invalid configuration or CAN interface."""


MAXIMUMS = {
    "RS03": {"velocity": 20.0, "effort": 60.0},
    "RS04": {"velocity": 15.0, "effort": 120.0},
}
REQUIRED_CHECKS = (
    "motor_secured",
    "power_supply_checked",
    "can_wiring_and_termination_checked",
    "motor_protocol_and_id_checked",
    "mechanical_limits_reviewed",
    "emergency_power_cutoff_ready",
    "supervisor_present",
)


def _finite_number(value, field):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise BenchError(f"{field} must be a finite number; replace any example placeholder")
    number = float(value)
    if not math.isfinite(number):
        raise BenchError(f"{field} must be finite")
    return number


def _strict_int(value, field, minimum, maximum):
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise BenchError(f"{field} must be an integer between {minimum} and {maximum}")
    return value


def load_bench_config(filename, *, require_approval=True):
    """Load a human-reviewed setup, rejecting unset limits and unsafe defaults."""
    path = Path(filename).expanduser().resolve()
    if not path.is_file():
        raise BenchError(f"No bench configuration file at {path}")
    try:
        config = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise BenchError(f"Invalid YAML in {path}: {exc}") from exc
    if not isinstance(config, dict):
        raise BenchError("Bench configuration must be a YAML mapping")
    model = config.get("model")
    if model not in MAXIMUMS:
        raise BenchError("model must be RS03 or RS04")

    _strict_int(config.get("can_id"), "can_id", 1, 255)
    if config.get("direction") not in (-1, 1) or isinstance(config.get("direction"), bool):
        raise BenchError("direction must be -1 or 1")
    kp = _finite_number(config.get("kp"), "kp")
    kd = _finite_number(config.get("kd"), "kd")
    if not 0 <= kp <= 5000 or not 0 <= kd <= 100:
        raise BenchError("kp or kd exceeds driver model profile range")
    gear_ratio = _finite_number(config.get("gear_ratio"), "gear_ratio")
    if gear_ratio <= 0:
        raise BenchError("gear_ratio must be positive")
    _finite_number(config.get("position_offset"), "position_offset")

    limits = config.get("limits")
    if not isinstance(limits, dict):
        raise BenchError("Missing limits mapping")
    lo = _finite_number(limits.get("position_min"), "limits.position_min")
    hi = _finite_number(limits.get("position_max"), "limits.position_max")
    vel = _finite_number(limits.get("velocity_abs"), "limits.velocity_abs")
    eff = _finite_number(limits.get("effort_abs"), "limits.effort_abs")
    if not -4 * math.pi <= lo < hi <= 4 * math.pi:
        raise BenchError("Position limits must satisfy -4*pi <= min < max <= 4*pi")
    if not 0 < vel <= MAXIMUMS[model]["velocity"]:
        raise BenchError("Velocity absolute limit is not within this motor model's range")
    if not 0 < eff <= MAXIMUMS[model]["effort"]:
        raise BenchError("Effort absolute limit is not within this motor model's range")

    # These limits are checked for physical engineering approval elsewhere.
    # A software range alone cannot establish that a motor motion is safe.
    if require_approval:
        if config.get("approved_for_hardware") is not True:
            raise BenchError("approved_for_hardware must be explicitly true")
        reviewer = config.get("reviewed_by")
        if not isinstance(reviewer, str) or not reviewer.strip():
            raise BenchError("reviewed_by is required for hardware activation")
        checks = config.get("checks")
        if not isinstance(checks, dict):
            raise BenchError("Missing checks mapping")
        missing = [name for name in REQUIRED_CHECKS if checks.get(name) is not True]
        if missing:
            raise BenchError("Unconfirmed bench safety check(s): " + ", ".join(missing))
    return config


def check_can_interface(name):
    """Reject vcan and non-SocketCAN links; verify an active 1 Mbit/s real CAN bus."""
    if not isinstance(name, str) or not name or not all(c.isalnum() or c in "_-" for c in name):
        raise BenchError("Invalid CAN interface name")
    try:
        result = subprocess.run(
            ["ip", "-details", "-json", "link", "show", "dev", name],
            text=True, capture_output=True, check=True, timeout=5,
        )
        links = json.loads(result.stdout)
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise BenchError(f"Cannot inspect CAN interface '{name}': {exc}") from exc
    if len(links) != 1:
        raise BenchError(f"CAN interface '{name}' not found")
    link = links[0]
    info = link.get("linkinfo", {})
    kind = info.get("info_kind")
    if kind != "can":
        raise BenchError(f"'{name}' is {kind!r}, not a physical SocketCAN interface")
    if "UP" not in link.get("flags", []):
        raise BenchError(f"'{name}' is not UP")
    bitrate = info.get("info_data", {}).get("bittiming", {}).get("bitrate")
    if bitrate != 1_000_000:
        raise BenchError(f"'{name}' bitrate is {bitrate!r}; driver expects 1000000")
    return link


def xacro_arguments(config):
    """Expand checked settings into explicit command limits (never unbounded)."""
    limits = config["limits"]
    return {
        "can_id": config["can_id"],
        "direction": config["direction"],
        "kp": config["kp"],
        "kd": config["kd"],
        "gear_ratio": config["gear_ratio"],
        "position_offset": config["position_offset"],
        "position_min": limits["position_min"],
        "position_max": limits["position_max"],
        "velocity_min": -limits["velocity_abs"],
        "velocity_max": limits["velocity_abs"],
        "effort_min": -limits["effort_abs"],
        "effort_max": limits["effort_abs"],
    }


def render_motor_description(package_share, config):
    """Render and check the *Pixel* RS03/RS04 URDF, not the upstream EL05 example."""
    model = config["model"].lower()
    description = Path(package_share) / "description" / f"pixel_{model}.urdf.xacro"
    args = ["xacro", str(description)]
    args += [f"{k}:={v}" for k, v in xacro_arguments(config).items()]
    try:
        result = subprocess.run(args, check=True, capture_output=True, text=True, timeout=15)
    except (OSError, subprocess.SubprocessError) as exc:
        raise BenchError(f"Xacro could not render the Pixel {model.upper()} configuration: {exc}") from exc
    try:
        robot = ET.fromstring(result.stdout)
    except ET.ParseError as exc:
        raise BenchError(f"Generated motor URDF is invalid: {exc}") from exc
    expected_joint = f"pixel_{model}_joint"
    hardware = robot.find("./ros2_control/hardware")
    joint = robot.find(f"./ros2_control/joint[@name='{expected_joint}']")
    if hardware is None or joint is None:
        raise BenchError("Generated URDF lacks the expected physical joint or hardware plugin")
    hparams = {e.get("name"): (e.text or "").strip() for e in hardware.findall("param")}
    jparams = {e.get("name"): (e.text or "").strip() for e in joint.findall("param")}
    if hparams.get("set_zero_on_activate") != "false" or hparams.get("clear_faults_on_activate") != "false":
        raise BenchError("Automated calibration or fault clearing must remain disabled")
    if jparams.get("model") != config["model"] or jparams.get("can_id") != str(config["can_id"]):
        raise BenchError("Motor model or CAN ID mismatch in generated URDF")
    if not all(k in jparams for k in (
        "command_position_min", "command_position_max",
        "command_velocity_min", "command_velocity_max",
        "command_effort_min", "command_effort_max")):
        raise BenchError("Missing operational command limits in generated URDF")
    return result.stdout
