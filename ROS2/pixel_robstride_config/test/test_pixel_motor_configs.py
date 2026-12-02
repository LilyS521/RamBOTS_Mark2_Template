"""Validate Pixel's RS03 and RS04 ROS 2 configurations."""

import re
import subprocess
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

PACKAGE_DIR = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize(
    "model,joint,controller_file",
    [
        ("RS03", "pixel_rs03_joint", "controllers.yaml"),
        ("RS04", "pixel_rs04_joint", "controllers_rs04.yaml"),
    ],
)
def test_pixel_motor_config(model, joint, controller_file):
    # Generate the URDF from the Pixel Xacro file.
    xacro_file = (
        PACKAGE_DIR / "description"
        / f"pixel_{model.lower()}.urdf.xacro"
    )

    result = subprocess.run(
        ["xacro", str(xacro_file)],
        capture_output=True,
        text=True,
        check=True,
    )

    root = ET.fromstring(result.stdout)

    # Verify the physical joint and ROS 2 control joint.
    assert root.find(f"./joint[@name='{joint}']") is not None

    control_joint = root.find(
        f"./ros2_control/joint[@name='{joint}']"
    )
    assert control_joint is not None

    motor_params = {
        param.attrib["name"]: (param.text or "").strip()
        for param in control_joint.findall("param")
    }

    assert motor_params["model"] == model
    assert motor_params["can_id"] == "1"

    # Confirm potentially dangerous automatic actions are off.
    hardware = root.find("./ros2_control/hardware")
    assert hardware is not None

    hardware_params = {
        param.attrib["name"]: (param.text or "").strip()
        for param in hardware.findall("param")
    }

    assert hardware_params["set_zero_on_activate"] == "false"
    assert hardware_params["clear_faults_on_activate"] == "false"

    # Verify three motion controller modes plus the state broadcaster use this joint.
    controllers = (
        PACKAGE_DIR / "config" / controller_file
    ).read_text()

    matches = re.findall(
        rf"(?m)^\s*-\s*{re.escape(joint)}\s*$",
        controllers,
    )

    assert len(matches) == 4

    print(f"PASS: {model} configuration validated")
