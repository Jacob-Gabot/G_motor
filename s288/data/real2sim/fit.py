"""Replay timestamped S288 commands in a single-axis numerical model."""
import csv
import json
from itertools import groupby
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import least_squares
from scipy.signal import cont2discrete, lfilter

ROOT = Path(__file__).resolve().parent
STEP = .001
HOLDOUT = 12.


def read_groups(path, keys):
    with path.open(newline="") as file:
        return [(key, list(rows)) for key, rows in groupby(
            csv.DictReader(file), lambda row: tuple(float(row[k]) for k in keys)
        )]


def column(rows, key):
    return np.array([float(row[key]) for row in rows])


def trajectory(rows):
    send = column(rows, "send_monotonic_s")
    receive = column(rows, "receive_monotonic_s") - send[0]
    return (send - send[0], receive, column(rows, "target_rad_s"),
            column(rows, "velocity"), column(rows, "position"),
            float(rows[0]["kd"]))


def replay(params, trial):
    inertia, damping, torque_lag, delay = params
    send, receive, target, _, position, kd = trial
    grid = np.arange(0, receive[-1] + 2 * STEP, STEP)
    # J dv/dt = torque - b*v; lag*dtorque/dt = kd*(target-v)-torque.
    numerator, denominator, _ = cont2discrete(
        ([kd], [inertia * torque_lag, inertia + damping * torque_lag,
                damping + kd]), STEP
    )
    # First form zero-order hold on the 1 ms grid, then shift by fractional delay.
    indices = np.searchsorted(send, grid, side="right") - 1
    held = target[np.maximum(indices, 0)]
    delayed = np.interp(grid - delay, grid, held, left=0)
    speed = lfilter(numerator.ravel(), denominator, delayed)
    displacement = cumulative_trapezoid(speed, grid, initial=0)
    return np.interp(receive, grid, speed), position[0] + np.interp(receive, grid, displacement)


def settling(receive, speed, brake):
    after = np.flatnonzero(receive >= brake)
    stable = np.maximum.accumulate(np.abs(speed[after])[::-1])[::-1] <= .1
    hits = np.flatnonzero(stable)
    return float(receive[after[hits[0]]] - brake) if len(hits) else None


def fit():
    inputs = read_groups(ROOT.parent / "S288_BRAKING.csv", ("stage_rad_s", "motor_id"))
    trials = {(int(motor), stage): trajectory(rows) for (stage, motor), rows in inputs}
    summary = {}
    fig, axes = plt.subplots(5, 2, figsize=(10, 11), sharex=True)
    for motor in sorted({key[0] for key in trials}):
        training = [trial for (axis, stage), trial in trials.items()
                    if axis == motor and stage != HOLDOUT]

        def residual(params):
            pieces = []
            for trial in training:
                speed, position = replay(params, trial)
                scale = max(abs(trial[2]))
                pieces.extend(((speed - trial[3]) / scale,
                               .25 * (position - trial[4]) / scale))
            return np.concatenate(pieces)

        result = least_squares(residual, [.015, .005, .008, .004],
                               bounds=([.0005, 0, .001, 0], [.2, .2, .1, .05]),
                               diff_step=.01)
        if not result.success:
            raise RuntimeError(result.message)
        summary[motor] = {
            "effective_inertia_kg_m2": result.x[0], "viscous_damping_nm_s_rad": result.x[1],
            "torque_lag_s": result.x[2], "effective_delay_s": result.x[3], "trials": {}}
        for (axis, stage), trial in trials.items():
            if axis != motor:
                continue
            send, receive, target, actual, position, _ = trial
            speed, simulated = replay(result.x, trial)
            brake = send[np.flatnonzero(target)[-1] + 1]
            summary[motor]["trials"][stage] = dict(
                holdout=stage == HOLDOUT, measured_peak_rad_s=float(max(actual)),
                simulated_peak_rad_s=float(max(speed)),
                measured_stop_s=settling(receive, actual, brake),
                simulated_stop_s=settling(receive, speed, brake),
                position_rmse_rad=float(np.sqrt(np.mean((position-simulated)**2))),
                velocity_rmse_rad_s=float(np.sqrt(np.mean((actual-speed)**2))))
            if stage == HOLDOUT:
                for ax, measured, predicted, unit in zip(
                        axes[motor], (actual, position-position[0]),
                        (speed, simulated-position[0]), ("rad/s", "rad")):
                    ax.plot(receive, measured, label="Measured")
                    ax.plot(receive, predicted, "--", label="Simulated")
                    ax.set_ylabel(f"ID {motor} ({unit})")
                    ax.axvline(brake, color=".7", linewidth=1)
    for ax in axes[0]:
        ax.legend()
    for ax in axes[-1]:
        ax.set_xlabel("Time (s)")
    axes[0, 0].set_title("Velocity")
    axes[0, 1].set_title("Relative position")
    fig.suptitle("Held-out 12 rad/s replay")
    fig.tight_layout()
    fig.savefig(ROOT / "holdout.png", dpi=150)
    return summary


def excitation():
    rows = read_groups(ROOT / "excitation.csv", ("motor_id", "segment"))
    expected = {(motor, segment) for motor in range(5) for segment in range(23)}
    if len(rows) != len(expected) or {key for key, _ in rows} != expected:
        raise ValueError("Excitation capture is incomplete")
    results = {}
    for (motor, _), samples in rows:
        speed = column(samples, "velocity")
        target = column(samples, "target_rad_s")
        sent = column(samples, "send_monotonic_s")
        receive = column(samples, "receive_monotonic_s") - sent[0]
        time = sent - sent[0]
        direction = int(samples[0]["direction"])
        entry = results.setdefault(int(motor), {"stair": {}, "sweep": {}})
        if samples[0]["experiment"] == "stair":
            tail = receive >= receive[-1] - .25
            position = column(samples, "position")[tail]
            mean = float(np.mean(speed[tail]))
            travel = float(position[-1]-position[0])
            entry["stair"][f"{direction:+d}/{target[0]:+.2f}"] = dict(
                mean_rad_s=mean, travel_rad=travel,
                sustained=bool(direction*mean >= .015 and direction*travel >= .004))
        else:
            frequency = float(samples[0]["frequency_hz"])
            if time[-1] < 4.8 / frequency:
                raise ValueError(f"Incomplete {frequency:g} Hz capture on ID {motor:g}")
            def harmonic(times, values):
                use = times >= 1 / frequency
                phase = 2 * np.pi * frequency * times[use]
                basis = np.column_stack((np.sin(phase), np.cos(phase), np.ones(sum(use))))
                sine, cosine, _ = np.linalg.lstsq(basis, values[use], rcond=None)[0]
                return complex(sine, cosine)
            response = harmonic(receive, speed) / harmonic(time, target)
            entry["sweep"][frequency] = dict(gain=abs(response),
                                             phase_deg=float(np.angle(response, deg=True)))
    fig, (gain_ax, phase_ax) = plt.subplots(2, 1, figsize=(7, 6), sharex=True)
    for motor, entry in results.items():
        sweep = entry["sweep"]
        gain_ax.semilogx(sweep.keys(), [v["gain"] for v in sweep.values()],
                         marker="o", label=f"ID {motor}")
        phase_ax.semilogx(sweep.keys(), [v["phase_deg"] for v in sweep.values()], marker="o")
    gain_ax.set_ylabel("Amplitude ratio")
    phase_ax.set_ylabel("Phase (deg)")
    phase_ax.set_xlabel("Command frequency (Hz)")
    gain_ax.legend()
    for ax in (gain_ax, phase_ax):
        ax.grid(True, alpha=.25)
    fig.tight_layout()
    fig.savefig(ROOT / "frequency_response.png", dpi=150)
    return results


if __name__ == "__main__":
    report = {"braking": fit()}
    if (ROOT / "excitation.csv").exists():
        report["excitation"] = excitation()
    (ROOT / "results.json").write_text(json.dumps(report, indent=2, allow_nan=False) + "\n")
