# Pixel ROS 2 computer-engineering handoff

## Delivered

- Pixel-specific ROS 2 RS03 and RS04 motor descriptions and controllers
- Parameterized Xacro overrides for CAN ID, direction, gains, offsets and bounded commands
- A gated real-SocketCAN launch (defaults to disarmed and starts nothing)
- Config validator, physical CAN interface preflight and motor-description checks
- Local bench configuration template with deliberately unset motion gains/limits
- Tests rejecting unset settings, unsafe launch approvals, virtual CAN, wrong bitrate
- Bench wiring/commissioning checklist and user documentation
- Original upstream RobStride ROS 2 packages left untouched

## Verified

- Original 131 automated tests passed on Ubuntu 24.04/ROS 2 Jazzy (GitHub Actions run #6, Dec. 2026)
- Upstream virtual CAN transport, fake motor protocol and `controller_manager` lifecycle passed in CI (run #6)
- This additional package's offline Python validation and syntax checks must run in CI after merging/pushing this change; no claim of physical test

## Not yet verified

- Real RS03/RS04 firmware compatibility and exact CAN ID
- Real USB-to-CAN adapter support/bitrate/wiring and motor power requirements
- Physical safety, encoder reference, correct rotation direction, gains, joint limits
- Any actual movement, communication-loss hardware response, or power isolation performance
- Final Jetson -> Teensy motor-control architecture; this is the interim **laptop -> SocketCAN -> motor** experimental path

## Definition of done

**Software preparation:** ROS 2 package builds, all unit/static/config/CI tests pass, launch resolves and preflight rejects unapproved parameters. Reviewed PR merged into Lily's `main`.

**Real motor control:** Must be separately demonstrated and signed off with the physical bench according to MOTOR_BENCH_CHECKLIST.md. Do not mark this complete based on simulation alone.
