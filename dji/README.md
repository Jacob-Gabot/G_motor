# DJI motor assets

[Four-motor studio](studio/DJI_MotorStudio.usda) · [Harness view](studio/previews/Wiring.png) · [Snail measurements](Snail_2305/data/README.md) · [Build guide](../USD_ASSETS.md)

![RoboMaster motors rendered at the same scale](studio/previews/Lineup.png)

| Motor | Axial extent | Meshes | Triangles | Rotating parts |
| --- | ---: | ---: | ---: | --- |
| [M2006 P36](M2006_P36/usd/M2006_P36.usd) | 64.8 mm | 36 | 148,582 | D shaft |
| [M3508 P19](M3508_P19/usd/M3508_P19.usd) | 98.4 mm | 41 | 382,453 | D shaft and retaining ring |
| [GM6020](GM6020/usd/GM6020.usd) | 45.0 mm | 12 | 72,456 | Hollow shaft, cap and rotor can |
| [Snail 2305](Snail_2305/usd/Snail_2305.usd) | 28.2 mm | 10 | 152,308 | Shaft and vented bell |

Each standalone USD has its origin at the lowest axial plane on the rotation axis. Rear projections may place that plane below the mounting face. The front faces local −Y. The `Output` transform rotates in degrees around local +Z. Keep the entire `usd/` folder when moving a motor.

Choose `/World/Lineup` for the collection. For `/World/Wiring`, set the three `Harness` prims to inherited visibility. Individual USD files show leads by default. The GM6020 has sockets only. Wiring is static. The Snail windings and printed markings approximate the visible product. Their appearance does not establish winding count or electrical configuration.

The M2006 shaft was separated from a closed source shell. The GM6020 duplicate casing geometry was removed. Gearbox internals are not animated. See the [parameter catalog](../parameters/motors.json) for vendor ratings and the [asset notices](../THIRD_PARTY.md) for sources.
