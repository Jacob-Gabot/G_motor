<p align="center">
  <a href="https://raw.githubusercontent.com/Jacob-Gabot/G_motor/main/docs/media/G_motor.mp4">
    <img src="docs/media/G_motor.gif" width="100%" alt="G_motor by Jacob_Ga. An animated tour of six Unitree and DJI motors rendered in Isaac Sim.">
  </a>
</p>

<p align="center">
  <strong>Six real-scale OpenUSD motors for Isaac Sim, with S288 and Snail 2305 bench data.</strong>
</p>

<p align="center">
  <a href="https://raw.githubusercontent.com/Jacob-Gabot/G_motor/main/docs/media/G_motor.mp4"><strong>Download the 1080p tour · 24 s</strong></a> &nbsp;·&nbsp;
  <a href="scenes/G_motor_showcase.usda">Open the scene</a> &nbsp;·&nbsp;
  <a href="parameters/motors.json">Motor parameters</a> &nbsp;·&nbsp;
  <a href="USD_ASSETS.md">Build from CAD</a> &nbsp;·&nbsp;
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

G_motor brings CAD geometry, motor specifications and real bench measurements into one repository. Use the motors as visual components in a robot, record the six-motor camera tour, or compare an S288 encoder trace against a fitted actuator model.

## Current status

| Motor | USD asset | Real-world data | Bench configuration |
| --- | :---: | --- | --- |
| Unitree S288 | Ready | [Real data available](s288/README.md) | Five unloaded servos, encoder feedback and braking trials |
| DJI Snail 2305 | Ready | [Real data available](dji/Snail_2305/data/README.md) | C615 ESC, 11.8 V, PLA reaction wheel and acoustic speed estimates |
| Unitree GO-M8010-6 | Ready | In progress | — |
| DJI M2006 P36 | Ready | In progress | — |
| DJI M3508 P19 | Ready | In progress | — |
| DJI GM6020 | Ready | In progress | — |

All six models have separate fixed and rotating parts. The USD assets do not include PhysX drives, collision proxies or identified rigid-body inertias.

## Start in Isaac Sim

```bash
git clone https://github.com/Jacob-Gabot/G_motor.git
cd G_motor
```

1. Open [G_motor_showcase.usda](scenes/G_motor_showcase.usda) with **File → Open** in Isaac Sim.
2. Choose **/World/Tour** in the viewport and press **Play**. Enable looping to repeat the 24-second sequence.
3. Switch to **/World/Overview** to keep all six motors in frame. The housings stay fixed while the outputs turn.

The repository includes the meshes, PBR textures and full-resolution rug. Opening the scenes requires no CAD tools or external asset server. See the [camera schedule and recording commands](scenes/README.md).

## Motor library

Click a picture for the full RTX render or a model name for its standalone USD. All assets use metres, Z up and a local +Z output axis.

| [Unitree S288](s288/usd/S288.usd) | [Unitree GO-M8010-6](8010/usd/GO_M8010_6.usd) | [DJI GM6020](dji/GM6020/usd/GM6020.usd) |
| :---: | :---: | :---: |
| [![S288 servo](previews/Servo.png)](previews/Servo.png) | [![GO-M8010-6 joint](previews/Joint.png)](previews/Joint.png) | [![GM6020 gimbal motor](dji/GM6020/previews/GM6020.png)](dji/GM6020/previews/GM6020.png) |
| Dual flanges · 26 mm | Output flange · 42.3 mm | Hollow rotor · 45 mm |
| **[DJI M2006 P36](dji/M2006_P36/usd/M2006_P36.usd)** | **[DJI M3508 P19](dji/M3508_P19/usd/M3508_P19.usd)** | **[DJI Snail 2305](dji/Snail_2305/usd/Snail_2305.usd)** |
| [![M2006 gearmotor](dji/M2006_P36/previews/M2006_P36.png)](dji/M2006_P36/previews/M2006_P36.png) | [![M3508 gearmotor](dji/M3508_P19/previews/M3508_P19.png)](dji/M3508_P19/previews/M3508_P19.png) | [![Snail 2305 outrunner](dji/Snail_2305/previews/Snail_2305.png)](dji/Snail_2305/previews/Snail_2305.png) |
| D shaft · 64.8 mm | D shaft · 98.4 mm | Rotor bell · 28.2 mm |

Dimensions above are axial CAD extents, including projecting shafts. For assembly origins, [Unitree geometry](USD_ASSETS.md) and [DJI wiring](dji/README.md) are documented separately. The [parameter catalog](parameters/motors.json) records units and sources. A null calibration marks a motor awaiting measurements.

## Catalog ratings and bench measurements

| Motor | Manufacturer reference | Bench result | How to read it |
| --- | --- | --- | --- |
| [S288](s288/README.md#speed-tracking) | [16.5 rad/s at 12 V, unloaded](https://www.unitree.com/cn/mobile/DigitalServo/) | **15.576 rad/s** median peak across five unloaded units | The peak was 5.60% below the command. Telemetry showed 11.0–11.5 V during the trials. |
| [Snail 2305](dji/Snail_2305/data/README.md#speed-and-load) | [21,000 rpm at 24 V, unloaded](https://www.robomaster.com/zh-CN/products/components/detail/2140) | **7,373 rpm** at 11.8 V and 1,650 µs with a C615 and PLA wheel | This acoustic estimate describes the highest pulse width tested under load. |

The voltage and load conditions differ from the catalog tests. Neither row establishes a motor performance shortfall at rated conditions.

### S288 braking and velocity feedback

The S288 baseline had a **0.78% median absolute peak-speed error**, yet predicted a stop **60 ms too early**. An accurate peak alone would have hidden the braking error.

[![S288 speed and displacement during braking, with measurements in teal and model predictions in orange](s288/braking_audit.png)](s288/braking_audit.json)

| Held-out 12 rad/s trial | Median across five unloaded motors |
| --- | ---: |
| Measured / simulated stop time | 110.2 / 50.2 ms |
| Velocity RMSE | 0.325 rad/s |
| Position RMSE | 14.92° |
| Measured / simulated displacement after the first brake reply | −3.72° / +5.30° |

A separate [velocity feedback check](s288/README.md#velocity-feedback) reconstructed reported speed from measured position. Filtering reduced the speed mismatch from 2.812 to **0.147 rad/s** over the first 16 brake replies. This diagnostic uses encoder data and leaves the simulation errors above unchanged.

Open [S288_holdout.usda](scenes/S288_holdout.usda) and select **/World/Comparison** to watch one unit at quarter speed. The left flange follows the encoder. The right follows the fitted model. [Reproduce the metrics](s288/README.md) using the included CSV files and Python, without connecting hardware.

### Snail 2305 under load

With the C615 and PLA wheel, the fitted braking time constant was **2.31×** the acceleration time constant (356.9 vs. 154.2 ms). Across three separately fitted step ranges, braking varied from 238.3 to 465.2 ms. See the [speed curve, step fits and replay instructions](dji/Snail_2305/data/README.md#speed-and-load).

[![Snail speed inferred from sound and replayed by the fitted model](dji/Snail_2305/data/response.png)](dji/Snail_2305/data/README.md)

## Next experiments

- Reconcile the encoder displacement and integrated velocity during S288 braking. Repeat under known loads and in both directions.
- Record synchronized commands and feedback for the remaining four motors. Publish separate fit and evaluation traces.
- Add low-complexity collision shapes and calibrated drives. Test tracking, stopping time and drift on unseen trajectories.

[Contributions](CONTRIBUTING.md) are welcome, especially recordings with operating conditions, units and a held-out test.

## License and attribution

Original code and documentation are available under the [MIT License](LICENSE). The [asset notices](THIRD_PARTY.md) cover CAD sources, trademarks, the NVIDIA SimReady rug and its CC BY 4.0 attribution. G_motor is an independent project.
