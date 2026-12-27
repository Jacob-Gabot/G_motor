# Snail 2305 bench data

The 19 December 2026 sweep used a RoboMaster Snail 2305, C615 controller and a 100 mm PLA reaction wheel at 11.8 V. The ESC received 200 Hz PWM on channel 2. The motor catalog lists the manufacturer's nominal 24 V specifications separately.

[Controller log](pwm.csv) · [Acoustic speed trace](extracted_speed_200Hz.csv) · [Steady-state samples](steady_state_curve.csv) · [Fit parameters](sysid_results_summary.json)

![Acoustic speed and fitted response](response.png)

## Replay

From the repository root, run `python dji/Snail_2305/data/replay.py` with NumPy installed. Add `--plot` to regenerate the chart with Matplotlib.

The speed estimate tracks the 42nd harmonic of the mechanical rotation frequency in a bench recording. Divide the tracked frequency by 42 and multiply by 2π to obtain rad/s. The trace is sampled at 200 Hz. Silent intervals can contain spurious estimates. The replay uses only samples above 8 dB harmonic SNR for scoring. The repository includes derived measurements and omits the ambient audio.

The fitted alignment adds 3.983 s to the host log clock to obtain recording time. The model uses a quadratic steady-state curve over 1150–1650 µs and separate acceleration and braking time constants of 154.2 and 356.9 ms. It reproduces the 32.00–51.75 s fitting window with an RMSE of about 32.1 rad/s and R² of 0.9714. Rounded coefficients and timestamps cause a small difference from the archived fit.

The same window was used for estimation and scoring. Independent testing and an encoder cross-check remain open. The reported wheel inertia and torque are estimates. The fitted response includes controller, supply and load effects.
