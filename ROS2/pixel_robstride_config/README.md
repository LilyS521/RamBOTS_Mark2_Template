# Pixel — RobStride ROS 2 bench bring-up

Colorado State University RamBOTs Senior Design — Robot **Pixel (Mark II)**.

This package prepares one real RS03 or RS04 motor to be controlled over **ROS 2 Jazzy -> Linux SocketCAN -> RobStride motor**. It is an interim laptop/USB-CAN bench experiment, not the final Jetson-to-Teensy architecture.

## What works today

- Upstream s2015-turtle RobStride ROS 2 driver builds on Jazzy
- Model-specific RS03/RS04 robot description files and YAML controllers
- GitHub Actions run #6: 131 tests passed, virtual-CAN transport, fake motor, and `controller_manager` integration all passed
- A guarded, *disarmed by default* single-motor launch and hardware preflight are included in this package

**IMPORTANT: Passing a simulation is not evidence of operating real motors.** The RS03/RS04 IDs, gains, directions, physical limits, power wiring and adapter must be verified with Luke/Lily/EE before hardware use.

## Contents

- `description/pixel_rs03.urdf.xacro` — RS03 config, accepts runtime verified parameters
- `description/pixel_rs04.urdf.xacro` — RS04 config, accepts runtime verified parameters
- `config/controllers.yaml`, `config/controllers_rs04.yaml` — per-model controller settings
- `config/bench_config.example.yaml` — **deliberately incomplete** hardware settings; do not use as-is
- `launch/pixel_single_motor.launch.py` — gated launch, defaults to no hardware action
- `pixel_robstride_config/bench.py` — validates configuration and SocketCAN interface, renders checked URDF
- `scripts/pixel_bench_preflight` — non-actuating terminal tool for validation
- `docs/MOTOR_BENCH_CHECKLIST.md` — physical safety and commissioning procedure
- `docs/HANDOFF.md` — what software can be claimed complete vs physical testing
- `test/` — original model validation plus additional bench/preflight tests

## Install in a ROS 2 Jazzy workspace

Use Ubuntu 24.04 native Linux or Jetson with a compatible SocketCAN adapter for physical CAN. The default WSL2 kernel used during this project did not support SocketCAN vcan; actual USB-CAN support depends on the adapter and kernel.

Place this package **and** the separate upstream `s2015-turtle/robstride_ros2` checkout in the same `src` directory. From the workspace root:

```bash
source /opt/ros/jazzy/setup.bash
rosdep update
rosdep install --from-paths src --ignore-src --rosdistro jazzy -r -y
colcon build --symlink-install --packages-up-to pixel_robstride_config
source install/setup.bash
colcon test --packages-select pixel_robstride_config --event-handlers console_direct+
colcon test-result --verbose
```

## Quick software-only preview (does NOT activate or move hardware)

```bash
ros2 launch pixel_robstride_config pixel_single_motor.launch.py
```

Expected: `DISARMED` informational log and no SocketCAN / ROS controller nodes.

Create the local bench file (copy the example into your home folder):

```bash
cp "$(ros2 pkg prefix pixel_robstride_config)/share/pixel_robstride_config/config/bench_config.example.yaml" ~/pixel_rs03_bench.yaml
```

Edit `~/pixel_rs03_bench.yaml` with **real reviewed hardware information**, not arbitrary example values. Leave `approved_for_hardware: false` until the entire bench checklist has been completed. Motor gains and limits are intentionally `null` and will fail preflight until reviewed.

After setting model, ID, gains, offsets and realistic limits, run the **non-actuating offline check**:

```bash
ros2 run pixel_robstride_config pixel_bench_preflight \
  --config ~/pixel_rs03_bench.yaml --offline
```

This validates the supplied config and generated RS03/RS04 robot description without checking any CAN device or approving startup.

## Real motor bench steps — supervised only

Read `docs/MOTOR_BENCH_CHECKLIST.md` first. The upstream motor driver uses **29-bit extended private CAN at 1 Mbit/s**; a CANopen or 11-bit MIT-mode motor will not work unchanged. Confirm adapter supports Linux SocketCAN. Follow the adapter vendor's installation/configuration procedure. Example for a supported interface **after confirming the correct adapter**:

```bash
sudo ip link set can0 down 2>/dev/null || true
sudo ip link set can0 type can bitrate 1000000 restart-ms 100
sudo ip link set can0 up
ip -details link show can0
```

These commands only configure the CAN network device; they do not verify electrical wiring, correct voltage or safety.

Once a reviewed YAML is completed and the motor is firmly secured with a physical power cutoff available:

```bash
ros2 run pixel_robstride_config pixel_bench_preflight \
  --config ~/pixel_rs03_bench.yaml --interface can0
```

If any check fails, do not arm. Once the team has approved activation and motor power is ready, run:

```bash
ros2 launch pixel_robstride_config pixel_single_motor.launch.py \
  arm:=true interface:=can0 config:=$HOME/pixel_rs03_bench.yaml
```

**WARNING: This hardware launch ENABLES the motor** through `ros2_control`; it is *not a passive read-only monitor*. It deliberately starts `joint_state_broadcaster` only, not an automatic position/velocity/effort command controller. Disconnect physical power if the motor behaves unexpectedly. The software gate is not a substitute for emergency stop wiring.

In separate terminal(s), with the same ROS domain:

```bash
source /opt/ros/jazzy/setup.bash
source ~/pixel_ros2_ws/install/setup.bash  # if that is the workspace actually used
ros2 control list_controllers
ros2 control list_hardware_components
ros2 topic echo /joint_states
ros2 topic echo /diagnostics
```

The actual workspace `install/setup.bash` path should match your development machine. When finished, shut down launch with Ctrl+C and isolate power according to the bench checklist.

## Motion command procedure

**Not enabled automatically.** After first real telemetry and physical sign-off, Luke/Lily should review a separate small displacement test from the *measured* joint position, including controller activation, commanded target, travel, motor torque and stop response. Do not send example absolute position targets: a motor can have an arbitrary starting offset and unexpected rotation direction.

## Technical notes

- `set_zero_on_activate=false` and `clear_faults_on_activate=false` prevent silent re-zeroing and fault clearing.
- Motor CAN watchdog uses 4000 ticks (approximately 0.2 seconds per upstream driver definition), but actual power loss and communication-loss behavior must be tested physically.
- The driver can enforce operational position/velocity/effort bounds on ROS commands, but it **cannot** establish that the chosen values are safe for the actual robot.
- `ros2_socketcan` supplies the Linux bridge. The core RobStride driver is CAN-bridge independent.
- RS03 and RS04 configuration files are separate one-motor examples; full quadruped multiple-ID URDF/controller setup is a later integration task.
- The upstream driver's `robstride_examples` launch defaults to another motor model and **must not be substituted for the Pixel-specific guarded launch**.

Driver: https://github.com/s2015-turtle/robstride_ros2 (MIT license). Original upstream code remains untouched.

The `docs/HANDOFF.md` document distinguishes completed software from unresolved real-hardware validation.
