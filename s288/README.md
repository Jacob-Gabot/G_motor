# S288 braking benchmark

[Measured traces](data/S288_BRAKING.csv) · [Per-motor fits](data/real2sim/results.json) · [Audit results](braking_audit.json) · [USD comparison](../scenes/S288_holdout.usda)

Five unloaded servos shared one bus. Their IDs run from 0 to 4. The speed loop used `kd = 0.5` with approximately 100 Hz feedback. Send and receive timestamps use monotonic seconds. Position is in radians and velocity in rad/s.

## Speed tracking

[Unitree lists](https://www.unitree.com/cn/mobile/DigitalServo/) a maximum no-load speed of 16.5 rad/s and a no-load current of 0.27 A at 12 V. The listed 0.6 N·m is a stall rating. The bench did not measure shaft torque or supply current independently.

We tested each servo individually. The command rose at 16 rad/s², held briefly and then dropped to zero. The last column compares the median of the five peak readings with that row's command.

| Command (rad/s) | Peak range (rad/s) | Median peak (rad/s) | Peak vs. command |
| ---: | ---: | ---: | ---: |
| 4 | 3.949–3.966 | 3.958 | −1.05% |
| 8 | 7.890–7.924 | 7.907 | −1.16% |
| 12 | 11.848–11.874 | 11.857 | −1.19% |
| 16.5 | 15.278–15.653 | 15.576 | −5.60% |

The largest gap appeared at the highest command. The log contains only two voltage readings, 11.0 and 11.5 V, with a 0.5 V telemetry step. A repeat with a calibrated terminal voltage measurement at 12 V is needed to separate voltage effects from speed limiting. The short peaks do not establish sustained maximum speed.

[All 20 trials](speed_trials.csv) · [Summary and filter parameters](observation.json)

## Velocity feedback

Why does the position trace move backward overall while integrating speed gives a positive displacement? A simple observation filter reproduces much of the discrepancy.

![Position differences, filtered speed and the corresponding brake displacements for five S288 servos](observation.png)

Calculate the backward difference of the reported position at each reply time. Start each trial at zero speed and run the filter over the full trace.

```text
d[k] = (q[k] − q[k−1]) / (t[k] − t[k−1])
y[k] = a y[k−1] + (1 − a) d[k]
```

A single coefficient **a = 0.5217** minimized squared speed residuals across the 4, 8 and 16.5 rad/s runs. Each window starts at the first reply to the zero command and includes 16 samples. On the 12 rad/s runs, the pooled RMSE against reported speed fell from **2.812 to 0.147 rad/s** across 80 samples. Integrating the reconstructed speed gives a median displacement of +7.08°, close to +7.02° from reported speed. The position channel gives −3.72° over the same interval.

The filter uses measured positions. Its score describes agreement between telemetry channels. The exercise neither identifies the firmware algorithm nor improves the command-driven model by itself. The 12 rad/s data were inspected during exploration and excluded from coefficient fitting. A fresh run with a synchronized external encoder can test the explanation.

## Reproduce the audit

Run from the repository root in a Python environment containing NumPy, SciPy and Matplotlib. No hardware interface is used.

```bash
python -m pip install numpy scipy matplotlib
python s288/braking_audit.py
python s288/observation_audit.py
```

The observation script regenerates the trial CSV, observation JSON and figure directly from the braking log. The braking script reads the frozen fit, then writes [braking_audit.json](braking_audit.json) and [braking_audit.png](braking_audit.png). To refit from scratch, run `python s288/data/real2sim/fit.py` first. It replaces the frozen results and generates holdout and frequency response plots. Back up the original fit for comparisons.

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
