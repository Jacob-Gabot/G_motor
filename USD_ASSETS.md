# Asset integration and rebuild guide

[Unitree studio](MotorStudio.usda) · [Rear view](previews/Back.png) · [DJI reference](dji/README.md) · [Six-motor tour](scenes/README.md)

![Unitree gearbox and servo at the same scale](previews/Pair.png)

## Reference a motor

Reference a single USD by its default prim. Keep its adjacent texture files together. The standalone assets use metres, Z up, a fixed `Body`, a rotating `Output` and a `Looks` scope. To rotate the output, set `xformOp:rotateZ` in degrees about local +Z. A simulation that reports radians must convert them before authoring this attribute.

```python
from pathlib import Path
from pxr import Usd, UsdGeom

stage = Usd.Stage.CreateInMemory()
UsdGeom.SetStageMetersPerUnit(stage, 1.0)
UsdGeom.SetStageUpAxis(stage, "Z")
motor = UsdGeom.Xform.Define(stage, "/Motor").GetPrim()
motor.GetReferences().AddReference(str(Path("s288/usd/S288.usd").resolve()))
angle = motor.GetChild("Output").GetAttribute("xformOp:rotateZ")
angle.Set(0.0, 0)
angle.Set(360.0, 120)
```

The Unitree origin is on the output axis halfway between the axial extremes. The S288 housing center lies 7.5 mm toward local −Y. Both servo flanges rotate together. The GO-M8010-6 moves its flange and six socket screws. Its 34 source solids are preserved. The S288 includes reconstructed sockets, contacts and seams. Finishes and small details are photo-informed approximations.

| Model | Local XYZ bounds in mm | Meshes | Triangles |
| --- | --- | ---: | ---: |
| [S288](s288/usd/S288.usd) | 20 × 34 × 26 | 25 | 190,598 |
| [GO-M8010-6](8010/usd/GO_M8010_6.usd) | 96.5 × 96.5 × 42.3 | 34 | 432,227 |

For physics, author separate links, simple collision proxies, mass properties and a revolute joint in a robot assembly layer. Bind the visual output to the driven link. Avoid using these detailed meshes as moving collision shapes. The tour contains presentation keyframes. Use the individual components for assembly.

## Validate or render

Use Python with OpenUSD, NumPy and Pillow. The recording and studio rendering scripts require Isaac Sim Python and RTX. The supplied views were captured with Isaac Sim 6.3.0-rc.22 and OpenUSD 26.08.

```bash
python tools/validate.py
python dji/tools/validate.py
python tools/check_scenes.py
python tools/render.py
python dji/tools/render.py
```

The two studio files include their own lights and cameras. Use `/World/Pair` for both Unitree motors. The rendering script temporarily hides the other model in each individual view.

## Optional CAD rebuild

The ready-to-use stages need no source CAD. To regenerate, set `G_MOTOR_CAD_ROOT` to a directory with these inputs. Match the original part ordering and check alignment after any source revision.

- `s288/Ref_Unitree_S288_Servo.step`
- `8010/GO-M8010-6*.stp` with a single matching GO model
- `snail/snail_2305_brushless_dc_motor.stp`

Use a separate CadQuery 2.8.0 environment with NumPy. The DJI source helper downloads the other three models from the RoboMaster CDN and verifies all four SHA-256 digests. You can supply a prefilled cache instead.

```bash
export G_MOTOR_CAD_ROOT=/path/to/cad
python tools/tessellate.py /tmp/unitree_meshes
python dji/tools/sources.py /tmp/rm_cad
python dji/tools/cad.py /tmp/rm_cad /tmp/rm_meshes
```

Switch to the Isaac Sim Python environment. Install the Lato font family in the Linux system font directory for printed markings. These commands overwrite the generated stages and textures.

```bash
python tools/build_usd.py /tmp/unitree_meshes
python dji/tools/build.py /tmp/rm_meshes
python dji/tools/studio.py
python tools/showcase.py
python tools/replay_s288.py
```

The final comparison generator also needs SciPy and Matplotlib. Repeat validation after rebuilding.
