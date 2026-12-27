"""Replay the recorded C615 sweep with the published, rounded fit parameters."""
import csv
import json
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent


def columns(path, fields):
    with (HERE / path).open(newline='') as stream:
        return np.array([[float(row[key]) for key in fields] for row in csv.DictReader(stream)]).T


def replay():
    report = json.loads((HERE/'sysid_results_summary.json').read_text())
    model = report['global_first_order_asymmetric_fit']
    coeffs = report['steady_state_fit']['quad_coeffs_in_u_minus_1000']
    time, pulse = columns(report['pwm_csv'], ('host_rel_s', 'pwm2_us'))
    active = (time >= 32.) & (time <= 51.75)
    time, pulse = time[active], pulse[active]
    at, omega, snr = columns(report['speed_csv'], ('t_audio_s', 'omega_rad_s', 'snr_42x_db'))
    sample = time + report['sync_alignment']['fitted_offset_s']
    measured = np.interp(sample, at, omega)
    valid = np.interp(sample, at, snr) > 8.
    target = np.maximum(0., np.polyval(coeffs, pulse - 1000.))
    predicted = np.empty_like(time)
    predicted[0] = measured[0]
    for i, dt in enumerate(np.diff(time), 1):
        prev = predicted[i-1]
        tau = model['tau_acc_ms' if target[i] >= prev else 'tau_brake_ms'] / 1000
        predicted[i] = prev + (1 - np.exp(-dt/tau))*(target[i]-prev)
    error = predicted[valid] - measured[valid]
    rmse = np.sqrt(np.mean(error**2))
    r2 = 1 - np.mean(error**2)/np.var(measured[valid])
    print(f'{valid.sum()} valid samples | RMSE {rmse:.2f} rad/s | R² {r2:.4f}')
    assert abs(rmse-model['rmse_rad_s']) < .1 and abs(r2-model['r2']) < .001

    return time, measured, predicted, valid


def chart(time, measured, predicted, valid):
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(12, 4))
    fig.subplots_adjust(top=.78, left=.08, bottom=.19, right=.97)
    fig.text(.04, .875, 'Snail 2305    /    C615 and PLA reaction wheel', size=19,
             color='#172D42', weight='bold')
    ax.plot(time, np.where(valid, measured, np.nan), lw=2, color='#007A77', label='Acoustic estimate')
    ax.plot(time, predicted, lw=1.8, color='#BF520B', ls='--', label='First-order fit')
    ax.set(xlabel='Time in sweep  (s)', ylabel='Speed  (rad/s)', xlim=(32, 51.75))
    ax.legend(ncol=2, loc='upper right', frameon=False)
    ax.grid(axis='y', color='#E2E9EE')
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6)
    fig.savefig(HERE/'response.png', dpi=145)


if __name__ == '__main__':
    import sys
    result = replay()
    if '--plot' in sys.argv:
        chart(*result)
