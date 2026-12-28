"""Check S288 velocity telemetry against position differences, offline."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.optimize import minimize_scalar

HERE = Path(__file__).resolve().parent
WINDOW = 16
TEST = 12.0


def read(file):
    with open(file, newline="") as f:
        return list(csv.DictReader(f))


def col(g, k):
    return np.array([float(r[k]) for r in g])


def med(a):
    return float(np.median(a))


def write(out, name, rows):
    with (out / name).open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


# Observation consistency only. No command-to-speed prediction and no access to future samples.
def filtered(a, record):
    dq = record[-1]
    y = np.zeros_like(dq)
    for j in range(1, len(y)):
        y[j] = a * y[j - 1] + (1 - a) * dq[j]
    return y


def err(a, r):
    i = r[5]
    return (filtered(a, r) - r[3])[i : i + WINDOW]


def plot(out, test, a):
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.9))
    fig.subplots_adjust(left=0.075, right=0.965, wspace=0.25, bottom=0.20, top=0.74)
    fig.text(
        0.044,
        0.90,
        "S288    /    What does the velocity channel measure?",
        weight="bold",
        size=19,
        color="#132d44",
    )
    fig.text(
        0.045,
        0.826,
        "12 rad/s    •    5 unloaded units    •    100 Hz feedback    •    Filter fitted at 4, 8 and 16.5 rad/s",
        color="#465b70",
        size=11,
    )
    for ax in axs:
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color="#dfebed")
        ax.axhline(0, color="#8496a8", lw=0.8)
        ax.set_xlabel("Time from first brake reply (ms)")
    colors = ["#64788a", "#007873", "#d3681c"]
    for j, label in enumerate(
        ["Position difference / dt", "Reported speed", "Filtered difference"]
    ):
        ys = []
        zs = []
        ts = []
        for r in test:
            _, _, t, v, q, i, dq = r
            k = slice(i, i + WINDOW)
            w = [dq, v, filtered(a, r)][j]
            x = q if j == 0 else cumulative_trapezoid(w, t, initial=0)
            ts.append((t[k] - t[i]) * 1000)
            ys.append(w[k])
            zs.append(np.degrees(x[k] - x[i]))
        for ax, z in zip(axs, [ys, zs]):
            ax.plot(
                np.median(ts, axis=0),
                np.median(z, axis=0),
                color=colors[j],
                ls=[":", "-", "--"][j],
                lw=2,
                marker="o" if j == 1 else None,
                ms=3,
                label=label,
            )
    axs[0].set_ylabel("Speed (rad/s)")
    axs[0].legend(frameon=False, fontsize=9)
    axs[1].set_ylabel("Displacement (deg)")
    axs[1].legend(
        [
            "Position channel",
            "Integrated reported speed",
            "Integrated filtered difference",
        ],
        frameon=False,
        fontsize=9,
        loc="center right",
    )
    fig.text(
        0.05,
        0.04,
        "Pointwise medians. The filter takes measured positions as input. This check compares two telemetry channels.",
        color="#465b70",
        size=10,
    )
    fig.savefig(out / "observation.png", dpi=165)
    plt.close(fig)


def main(out=HERE):
    report = {}
    b = read(HERE / "data/S288_BRAKING.csv")
    sets = []
    rows = []
    for stage in [4, 8, 12, 16.5]:
        for mid in range(5):
            g = [
                r
                for r in b
                if float(r["stage_rad_s"]) == stage and int(r["motor_id"]) == mid
            ]
            assert g and all(
                r["timed_out"] == "False" and int(r["errors"]) == 0 for r in g
            )
            t = col(g, "receive_monotonic_s")
            v, q, u, V = [
                col(g, k) for k in ("velocity", "position", "target_rad_s", "voltage")
            ]
            i = np.flatnonzero(u)[-1] + 1
            assert np.all(np.diff(t) > 0) and u[i] == 0 and len(t) - i >= WINDOW
            raw = np.r_[0, np.diff(q) / np.diff(t)]
            sets.append((stage, mid, t, v, q, i, raw))
            rows.append(
                dict(
                    command_rad_s=stage,
                    motor_id=mid,
                    peak_rad_s=max(v),
                    final_30_mean_rad_s=v[i - 30 : i].mean(),
                    plateau_V_median=med(V[u == stage]),
                    peak_vs_command_pct=100 * (max(v) / stage - 1),
                    V_at_peak=V[v.argmax()],
                )
            )
    write(out, "speed_trials.csv", rows)
    report["s288_speed"] = []
    for stage in [4, 8, 12, 16.5]:
        rr = [r for r in rows if r["command_rad_s"] == stage]
        peaks = col(rr, "peak_rad_s")
        report["s288_speed"].append(
            dict(
                command=stage,
                median_peak=med(peaks),
                min_peak=min(peaks),
                max_peak=max(peaks),
                peak_tracking_pct=100 * (med(peaks) / stage - 1),
                median_last30=med(col(rr, "final_30_mean_rad_s")),
            )
        )
    a = minimize_scalar(
        lambda x: np.mean(
            np.concatenate([err(x, r) for r in sets if r[0] != TEST]) ** 2
        ),
        method="bounded",
        bounds=(0, 0.99),
    ).x
    test = [r for r in sets if r[0] == TEST]

    def score(x):
        return np.sqrt(np.mean(np.concatenate([err(x, r) for r in test]) ** 2))

    def disp(r):
        pos = cumulative_trapezoid(filtered(a, r), r[2], initial=0)
        return np.degrees(pos[-20:].mean() - pos[r[5]])

    report["s288_observation_diagnostic"] = dict(
        alpha=a,
        train_commands=[4, 8, 16.5],
        test_command=TEST,
        window_samples=WINDOW,
        raw_rmse_rad_s=score(0.0),
        filtered_rmse_rad_s=score(a),
        integral_filtered_deg_median=med([disp(r) for r in test]),
    )
    (out / "observation.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n"
    )
    plot(out, test, a)


if __name__ == "__main__":
    main()
