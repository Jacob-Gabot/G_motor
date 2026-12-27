"""Offline audit of the 12 rad/s S288 holdout. No hardware access.

Run with /usr/bin/python3 -B braking_audit.py [path/to/data].
Requires the original capture, real2sim/fit.py and its frozen results.json.
"""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from scipy.integrate import cumulative_trapezoid

HERE = Path(__file__).resolve().parent
PARAMS = ("effective_inertia_kg_m2", "viscous_damping_nm_s_rad",
          "torque_lag_s", "effective_delay_s")


def audit(folder):
    sys.path.insert(0, str(folder / "real2sim"))
    import fit
    models = json.loads((folder / "real2sim/results.json").read_text())["braking"]
    groups = fit.read_groups(folder / "S288_BRAKING.csv", ("stage_rad_s", "motor_id"))
    report, traces = [], []
    for (stage, motor), rows in groups:
        if stage != 12:
            continue
        model = models[str(int(motor))]
        if not model["trials"]["12.0"]["holdout"]:
            raise ValueError("Expected 12 rad/s to be held out")
        trial = fit.trajectory(rows)
        sent, t, u, v, q, _ = trial
        vs, qs = fit.replay([model[k] for k in PARAMS], trial)
        i = np.flatnonzero(u)[-1] + 1
        brake = sent[i]
        ms = (t - brake) * 1000
        # Use the first reply to the zero command as a common event index.
        # Each trace has its own offset removed only for the local displacement.
        def degrees(x):
            return np.rad2deg(x - x[i])

        def final(x):
            return float(np.mean(degrees(x)[-20:]))

        def stop(x):
            val = fit.settling(t, x, brake)
            return None if val is None else val * 1000

        def rmse(x):
            return float(np.sqrt(np.mean(x**2)))

        abs_q = np.unwrap(fit.column(rows, "absolute_position"))
        integrated = cumulative_trapezoid(v, t, initial=0)
        report.append(dict(
            motor_id=int(motor), median_dt_ms=float(np.median(np.diff(ms))),
            measured_stop_ms=stop(v), predicted_stop_ms=stop(vs),
            peak_error_pct=float(100 * abs(max(vs) - max(v)) / max(v)),
            full_position_rmse_deg=rmse(np.rad2deg(qs - q)),
            full_velocity_rmse_rad_s=rmse(vs - v),
            position_delta_deg=final(q), absolute_encoder_delta_deg=final(abs_q),
            integrated_velocity_delta_deg=final(integrated), predicted_delta_deg=final(qs)))
        traces.append((ms, v, vs, degrees(q), degrees(qs)))
    if sorted(r["motor_id"] for r in report) != list(range(5)):
        raise ValueError("Expected one record per ID, 0 through 4")
    return report, traces


def plot(report, traces):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    navy, teal, orange, muted = "#172D42", "#007A77", "#BF520B", "#4D6376"
    fig, axes = plt.subplots(1, 2, figsize=(12, 5.3))
    fig.subplots_adjust(left=.073, right=.958, top=.73, bottom=.225, wspace=.25)
    fig.text(.04, .9, "S288    /    Braking from 12 rad/s", color=navy, fontsize=21, weight="bold")
    fig.text(.04, .826, "HELD-OUT COMMAND     •     5 unloaded motors     •     100 Hz feedback     •     Kd = 0.5", color=muted, fontsize=11)
    for ax, col, label in zip(axes, [1, 3], ["Velocity  (rad/s)", "Displacement from first brake reply  (deg)"]):
        ax.set_title(label, loc="left", fontsize=12, color=navy, pad=12, weight="bold")
        ax.grid(axis="y", color="#E2E9EE")
        ax.axhline(0, color="#A8B8C6", lw=.9)
        ax.axvline(0, color="#A8B8C6", lw=.9, ls=":")
        for idx, color, style in [(col, teal, "-"), (col+1, orange, "--")]:
            for tr in traces:
                ax.plot(tr[0], tr[idx], style, color=color, lw=1, alpha=.34)
            med_t = np.median([tr[0] for tr in traces], axis=0)
            med_y = np.median([tr[idx] for tr in traces], axis=0)
            ax.plot(med_t, med_y, style, color=color, lw=2, marker="o", ms=3.6,
                    label="Measured" if idx == col else "Baseline")
        ax.set(xlim=(-12, 155), xticks=np.arange(0, 151, 25))
        ax.set_xlabel("Time since zero-speed command  (ms)", color=muted, labelpad=8)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, colors=muted)
    axes[1].set_ylim(-9, 10)
    axes[0].legend(loc="upper right", frameon=False, fontsize=10)
    def median(key):
        return np.median([m[key] for m in report])
    for key, color, y in [("measured_stop_ms",teal,3.5), ("predicted_stop_ms",orange,6.5)]:
        x = median(key)
        axes[0].plot([x,x],[0,y-.3],lw=1,ls=":",color=color)
        axes[0].text(x, y, f"{x:.0f} ms", color=color, ha="center", weight="bold")
    for key, color, dy in [("position_delta_deg",teal,.65), ("predicted_delta_deg",orange,-1.2)]:
        val = median(key)
        axes[1].text(149, val+dy, f"{val:+.2f}°", color=color, ha="right", weight="bold")
    fig.text(.04,.055,"Bold curves show pointwise medians. Settling requires |velocity| ≤ 0.1 rad/s through the end of the recording.",
             color=muted, fontsize=10)
    fig.savefig(HERE / "braking_audit.png", dpi=155)
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workspace", type=Path, nargs="?", default=HERE / "data")
    metrics, curves = audit(parser.parse_args().workspace.resolve())
    plot(metrics, curves)
    result = json.dumps(metrics, indent=2, allow_nan=False)
    (HERE / "braking_audit.json").write_text(result + "\n")
    print(result)
