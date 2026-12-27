# Contributing to G_motor

Please keep changes focused on one asset, test protocol or model improvement. Include the source revision, units and a description of what you verified.

## Bench data

Record motor variant, load, driver, supply voltage, firmware, command mode, sampling rate and clock alignment. Distinguish direct measurements from inferred quantities. Keep command and feedback timestamps. Share only material you are authorized to publish and remove local paths or private recordings.

Document the fitting window and reserve independent trials for evaluation. Report speed and position errors, settling criteria and the operating range. A change that improves peak speed can still make braking worse. Link the results from [the catalog](parameters/motors.json) and update the README status table.

## Visual assets

Retain metre units, Z up, the output pivot and relative texture paths. Include a rendered front view and a dimensional check. Keep rigs, cameras and lights in a separate stage. Record CAD provenance and licensing in [THIRD_PARTY.md](THIRD_PARTY.md).

Run the checks in the [build guide](USD_ASSETS.md). For data changes, replay the affected benchmark and include before-and-after metrics in the pull request.
