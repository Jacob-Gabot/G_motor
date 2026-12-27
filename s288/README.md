# S288 braking benchmark

[Measured traces](data/S288_BRAKING.csv) · [Per-motor fits](data/real2sim/results.json) · [Audit results](braking_audit.json) · [USD comparison](../scenes/S288_holdout.usda)

Five unloaded servos shared one bus. Their IDs run from 0 to 4. The speed loop used `kd = 0.5` with approximately 100 Hz feedback. Send and receive timestamps use monotonic seconds. Position is in radians and velocity in rad/s.

## Reproduce the audit

Run from the repository root in a Python environment containing NumPy, SciPy and Matplotlib. No hardware interface is used.

```bash
python -m pip install numpy scipy matplotlib
python s288/braking_audit.py
```

This reads the frozen fit, then writes [braking_audit.json](braking_audit.json) and [braking_audit.png](braking_audit.png). To refit from scratch, run `python s288/data/real2sim/fit.py` first. It replaces the frozen results and generates holdout and frequency response plots. Back up the original fit for comparisons.

## Watch a trial

The [comparison stage](../scenes/S288_holdout.usda) shows motor ID 0 at 0.25× speed. Select `/World/Comparison` and play or scrub near frame 372, when the zero-speed command is sent. Teal on the left follows measured position and orange on the right follows the model. Both start at the same angle. The colored indices are visual aids added to the scene.

Rebuild for another ID with `python tools/replay_s288.py --motor 3` in an environment with OpenUSD, SciPy, NumPy and Matplotlib. This overwrites the comparison stage. Use ID 0 to restore the published trial.

## Model and protocol

For each motor, fit the 4, 8 and 16.5 rad/s runs. Reserve the entire 12 rad/s run for evaluation. The model integrates speed to obtain position, aligns the first encoder sample and uses a delayed, zero-order-held command on a 1 ms grid.

```text
J dω/dt = τ − bω
T dτ/dt = kd (u(t − delay) − ω) − τ
```

The four fitted parameters describe effective inertia, viscous damping, torque lag and delay under these test conditions. Do not treat these values as independent physical rotor measurements. Predictions are sampled at reply times. Settling time starts at the first zero command after the run and ends when absolute speed stays at or below 0.1 rad/s for the rest of the recording.

The plot removes each position trace's offset at the first brake reply. The reported position RMSE uses the whole trial. The final displacement averages the last 20 samples. Median reported displacement is −3.72°, while integrating the reported speed gives +7.02°. The cause remains open. The baseline should be evaluated again with synchronized external position measurements.

[Excitation data](data/real2sim/excitation.csv) includes bidirectional low-speed steps and 0.35 rad/s sine commands at 0.5, 1, 2, 4 and 8 Hz. The frequency response includes bus and sampling delays.
