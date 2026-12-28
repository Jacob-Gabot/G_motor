"""Compare the C615 sweep with catalog values and chart the archived step fits."""

import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

import replay

HERE = Path(__file__).resolve().parent
STEPS = ("step_low_1160_1450", "step_mid_1200_1500", "step_high_1350_1650")


def main(out=HERE):
    motor = json.loads((HERE.parents[2] / "parameters/motors.json").read_text())[
        "Snail_2305"
    ]
    archive = json.loads((HERE / "sysid_results_summary.json").read_text())
    supply = archive["test_conditions"]["voltage_v"]
    with (HERE / "steady_state_curve.csv").open(newline="") as f:
        curve = sorted(csv.DictReader(f), key=lambda r: float(r["pwm_us"]))
    pulse = np.array([float(row["pwm_us"]) for row in curve])
    speed = np.array([float(row["rpm"]) for row in curve])
    assert np.all(np.diff(pulse) > 0) and (pulse[0], pulse[-1]) == (1150, 1650)
    kv_reference = supply * motor["speed_constant_rpm_per_V"]
    _, measured, predicted, valid = replay.replay()
    error = predicted[valid] - measured[valid]
    fit = archive["global_first_order_asymmetric_fit"]
    local = [archive["per_stage_fits"][key] for key in STEPS]
    result = dict(
        catalog_no_load_rpm=motor["output_no_load_rpm"],
        catalog_voltage_V=motor["rated_voltage_V"],
        bench_voltage_V=supply,
        bench_rpm_at_1650_us=float(speed[-1]),
        ideal_kv_reference_rpm=kv_reference,
        fraction_of_kv_reference=float(speed[-1] / kv_reference),
        tau_acc_ms=fit["tau_acc_ms"],
        tau_brake_ms=fit["tau_brake_ms"],
        brake_to_acc_ratio=fit["tau_brake_ms"] / fit["tau_acc_ms"],
        replay_valid_samples=int(valid.sum()),
        in_sample_rmse_rad_s=float(np.sqrt(np.mean(error**2))),
        in_sample_r2=float(1 - np.mean(error**2) / np.var(measured[valid])),
        notes="Loaded acoustic speed estimate. The KV reference is a scale only. Scoring uses the fitting interval.",
    )
    (out / "operating_points.json").write_text(
        json.dumps(result, indent=2, allow_nan=False) + "\n"
    )
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.9))
    fig.subplots_adjust(left=0.08, right=0.97, bottom=0.21, top=0.74, wspace=0.27)
    navy, teal, orange, grey = "#172D42", "#007A77", "#BF520B", "#465B70"
    fig.text(
        0.044,
        0.90,
        "Snail 2305    /    Speed and response under load",
        size=19,
        weight="bold",
        color=navy,
    )
    fig.text(
        0.045,
        0.826,
        f"C615 controller    •    {supply:g} V    •    100 mm PLA reaction wheel    •    Acoustic speed estimates",
        size=11,
        color=grey,
    )
    for ax in (left, right):
        ax.spines[["right", "top"]].set_visible(False)
        ax.grid(axis="y", color="#DFEBED")
        ax.set_axisbelow(True)
    left.plot(pulse, speed, "o-", color=teal, lw=2)
    left.set(
        xlabel="PWM pulse width (µs)",
        ylabel="Speed (rpm)",
        ylim=(0, 8700),
        xticks=pulse[::2],
    )
    left.annotate(
        f"{speed[-1]:,.0f} rpm",
        (pulse[-1], speed[-1]),
        xytext=(-5, 9),
        textcoords="offset points",
        ha="right",
        color=teal,
        weight="bold",
    )
    x = np.arange(len(STEPS))
    for dx, field, label, color in [
        (-0.185, "tau_acc_ms", "Acceleration", teal),
        (0.185, "tau_brake_ms", "Braking", orange),
    ]:
        bars = right.bar(
            x + dx, [r[field] for r in local], 0.36, color=color, label=label
        )
        right.bar_label(bars, fmt="%.1f", padding=3, fontsize=9)
    right.set_xticks(x, [k.split("_")[-2] + "–" + k.split("_")[-1] for k in STEPS])
    right.set(
        xlabel="PWM step range (µs)", ylabel="Fitted time constant (ms)", ylim=(0, 560)
    )
    right.legend(loc="upper left", frameon=False, ncol=2, fontsize=9)
    fig.text(
        0.045,
        0.04,
        "Each bar uses a separate step fit. The full sweep gives 154.2 ms for acceleration and 356.9 ms for braking.",
        size=10,
        color=grey,
    )
    fig.savefig(out / "operating_points.png", dpi=165)
    plt.close(fig)


if __name__ == "__main__":
    main()
