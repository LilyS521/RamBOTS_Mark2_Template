# Pixel - RobStride ROS 2 Configuration

Colorado State University RamBOTs Senior Design Project.

This package provides ROS 2 configurations and automated
tests for Pixel's RobStride motors.

## Hardware
- RobStride RS03: Leg joints
- RobStride RS04: Candidate hip joints
- NVIDIA Jetson Orin Nano: Planned high-level computer
- Teensy 4.1: Planned low-level controller

Current development uses laptop-based ROS 2 with the
2015-turtle RobStride driver.

## Software
- Ubuntu 24.04
- ROS 2 Jazzy
- robstride_ros2 by s2015-turtle
- ros2_control

Upstream driver:
https://github.com/s2015-turtle/robstride_ros2

## Contents
- description/pixel_rs03.urdf.xacro
- description/pixel_rs04.urdf.xacro
- config/controllers.yaml
- config/controllers_rs04.yaml
- test/test_pixel_motor_configs.py

## Installation

Clone the upstream RobStride repository and this package
into the src directory of a ROS 2 workspace.

Install dependencies:

    rosdep install --from-paths src --ignore-src -r -y

Build:

    colcon build --symlink-install
    source install/setup.bash

## Testing

Run Pixel configuration tests:

    colcon test --packages-select pixel_robstride_config
    colcon test-result --verbose

## Current Results

- Upstream RobStride build successful
- Upstream automated tests passed
- RS03 configuration validated
- RS04 configuration validated
- Pixel-specific automated tests passed
- Latest workspace test report: 131 tests passed

## Limitations

- No physical motor testing completed
- End-to-end virtual CAN testing not completed
- WSL2 kernel currently lacks vcan support
- CAN IDs and controller gains require hardware verification
- Mechanical joint limits require verification

Do not use the example configurations for unrestricted
physical motor operation without reviewing safety limits.

## Credits

Uses configuration examples adapted from:
s2015-turtle/robstride_ros2 (MIT License).
Original upstream driver remains separate and unchanged.
