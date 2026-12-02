# Pixel single-motor bench test — hardware sign-off checklist

**Phase:** Motor not yet tested. This file must be reviewed by Luke / Lily and the EE hardware owner before attempting a physical motor startup. The ROS 2 driver automatically **enables** a motor on hardware activation; this is NOT passive read-only inspection.

## Before applying motor power

- [ ] Identify physical motor model and record RS03/RS04 label, firmware and CAN ID
- [ ] Confirm motor is set to the **RobStride private 29-bit extended-frame protocol**, *not* CANopen or 11-bit MIT
- [ ] Confirm power supply specifications from the actual motor documentation and inspect wiring/polarity/fusing
- [ ] Confirm USB-to-CAN adapter works with **Linux SocketCAN** and exposes `can0` or another real CAN interface
- [ ] Confirm **1 Mbit/s** CAN bitrate, CAN_H/CAN_L, common reference as appropriate, and correct end-of-bus termination
- [ ] Secure motor/fixture and ensure no pinch points, free-spinning sharp edges, or attached robotic leg in initial test
- [ ] Provide a physical power-disconnect / emergency-stop method; test that mechanism independently before motor energizing
- [ ] Validate mechanical joint travel and zero/offset; record direction and any gear transforms
- [ ] Agree on modest gain and tight per-axis position, velocity and effort limits appropriate to this exact fixture
- [ ] Confirm team supervisor present and clear of moving parts
- [ ] Keep `set_zero_on_activate=false` and `clear_faults_on_activate=false` unless an approved calibration procedure says otherwise

## Bring-up progression

1. Start with adapter physically connected and **motor power OFF**; inspect interface using `ip -details link show can0`
2. Configure and bring up the adapter as documented by its vendor; set 1 Mbit/s as required by the RobStride private CAN protocol
3. Create a local bench YAML from `config/bench_config.example.yaml` (never commit unreviewed calibrations)
4. Run offline preflight after completing model, ID, gains and limits
5. Run real-interface preflight once all readiness checks are genuinely complete
6. With a supervisor and hardware cutoff ready, power the motor and run guarded launch with `arm:=true` **only after the previous checks pass**
7. Inspect ROS logs; monitor `/diagnostics`, `/joint_states`, controller state, faults and CAN feedback; do **not** activate any motion controller yet
8. If the motor gives unexpected behavior, cut physical power immediately and investigate, rather than repeatedly restarting software
9. Only after telemetry and fault response are satisfactory should the team design a separately reviewed, small incremental command test
10. Record current draw, CAN errors, measured joint position, direction, tested gains, motor temperature, and emergency-stop result

## Physical sign-off (complete on paper or in team records)

Motor label / CAN ID: ____________________

Adapter model and interface: ____________________

Power supply and tested cutoff: ____________________

Motor firmware protocol and bitrate: ____________________

Safe mechanical travel and offset: ____________________

Approved gains and command limits: ____________________

Supervisor / date / result: ____________________

**Important:** Passing GitHub Actions (131 tests plus virtual CAN integration) proves a useful software baseline. It does not prove physical actuator safety or a successful real motor test.
