# Snail 2305 bench data

The 19 December 2026 sweep used a RoboMaster Snail 2305, C615 controller and a 100 mm PLA reaction wheel at 11.8 V. The ESC received 200 Hz PWM on channel 2. The motor catalog lists the manufacturer's nominal 24 V specifications separately.

[Controller log](pwm.csv) · [Acoustic speed trace](extracted_speed_200Hz.csv) · [Steady-state samples](steady_state_curve.csv) · [Fit parameters](sysid_results_summary.json)

![Acoustic speed and fitted response](response.png)

## Speed and load

| Quantity | [DJI catalog](https://www.robomaster.com/zh-CN/products/components/detail/2140) | C615 bench |
| --- | --- | --- |
| Supply | 24 V rated | 11.8 V setting |
| Speed | 21,000 rpm unloaded | 7,373.1 rpm at 1,650 µs with the wheel |
| Time constant | 150 ms mechanical | 154.2 ms accelerating, 356.9 ms braking |
| Inertia | 1.84 × 10⁻⁶ kg·m² rotor | 2.084 × 10⁻⁵ kg·m² estimated wheel alone |

The catalog speed constant of 875 rpm/V gives **10,325 rpm** at 11.8 V by simple multiplication. The highest recorded steady point reached 71.4% of that reference. The command pulse width does not specify the inverter duty cycle. Load, controller settings and terminal voltage also affect speed, so this fraction cannot establish efficiency or a deficit against the 24 V rating.

![Acoustic speed at eleven PWM settings and separately fitted acceleration and braking time constants](operating_points.png)

The global fit gives a braking time constant **2.31 times** the acceleration time constant. The individual step fits show how much the result changes with the operating range.

| PWM step (µs) | Acceleration (ms) | Braking (ms) |
| ---: | ---: | ---: |
| 1,160–1,450 | 144.6 | 238.3 |
| 1,200–1,500 | 147.4 | 370.7 |
| 1,350–1,650 | 190.2 | 465.2 |

The numerical proximity of 154.2 ms to the catalog's 150 ms does not validate the bare motor's mechanical time constant. These fits include the controller and wheel. An independent test should log optical speed and ESC terminal voltage alongside the PWM commands.

## Replay

From the repository root, run `python dji/Snail_2305/data/replay.py` with NumPy installed. Add `--plot` to regenerate the chart with Matplotlib.

To reproduce the [operating-point summary](operating_points.json) and figure, install Matplotlib alongside NumPy and run the following from the repository root.

```bash
python dji/Snail_2305/data/operating_points.py
```

This runs the existing replay and reads the archived step fits and steady-state CSV. It does not refit the original audio.

The speed estimate tracks the 42nd harmonic of the mechanical rotation frequency in a bench recording. Divide the tracked frequency by 42 and multiply by 2π to obtain rad/s. The trace is sampled at 200 Hz. Silent intervals can contain spurious estimates. The replay uses only samples above 8 dB harmonic SNR for scoring. The repository includes derived measurements and omits the ambient audio.

The fitted alignment adds 3.983 s to the host log clock to obtain recording time. The model uses a quadratic steady-state curve over 1150–1650 µs and separate acceleration and braking time constants of 154.2 and 356.9 ms. It reproduces the 32.00–51.75 s fitting window with an RMSE of about 32.1 rad/s and R² of 0.9714. Rounded coefficients and timestamps cause a small difference from the archived fit.

The same window was used for estimation and scoring. Independent testing and an encoder cross-check remain open. The reported wheel inertia and torque are estimates. The fitted response includes controller, supply and load effects.
