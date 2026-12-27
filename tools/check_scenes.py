"""Check portability, framing, timing, spindle motion and S288 replay without Kit."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from pxr import Usd, UsdGeom as Geo, UsdUtils
from showcase import ROOT, MOTORS, FPS, SECONDS, SCENE, vertices


def inspect(path):
    layers, assets, missing = UsdUtils.ComputeAllDependencies(str(path))
    assert not missing, missing
    for f in [layer.realPath for layer in layers] + list(assets):
        assert Path(f).resolve().is_relative_to(ROOT), f
    s = Usd.Stage.Open(str(path))
    assert Geo.GetStageMetersPerUnit(s) == 1. and Geo.GetStageUpAxis(s) == 'Z'
    return s


def framed(camera, pts, time):
    cam = camera.GetCamera(time)
    transform = np.array(cam.transform.GetInverse())
    pos = pts @ transform[:3, :3] + transform[3, :3]
    assert np.all(pos[:, 2] < 0.)
    half = np.array([cam.horizontalAperture, cam.verticalAperture]) / (2*cam.focalLength)
    ndc = np.abs(pos[:, :2] / pos[:, 2:3]) / half
    assert ndc.max() < .99, (time, ndc.max())


s = inspect(SCENE)
models = json.loads((ROOT/'parameters/motors.json').read_text())
end = FPS * SECONDS
assert s.GetEndTimeCode() == end and s.GetTimeCodesPerSecond() == FPS
cam = Geo.Camera.Get(s, '/World/Tour')
assert cam.GetCamera(0).transform == cam.GetCamera(end).transform
assert len(cam.GetFocusDistanceAttr().GetTimeSamples()) == end + 1
assert len(vertices(s.GetPrimAtPath('/World/Rug'))) == 228344
maps = list((ROOT/'scenes/rug/Textures').glob('*.png'))
assert len(maps) == 3
for path in maps:
    with Image.open(path) as im:
        assert im.size == (4096, 4096)
        im.verify()
for index, (name, _, _, _, _, turns, _) in enumerate(MOTORS):
    motor = s.GetPrimAtPath('/World/' + name)
    params = models[name]
    assert (ROOT/params['usd']).resolve() in [Path(a.layer.realPath) for a in motor.GetPrimStack()]
    src = Usd.Stage.Open(str(ROOT/params['usd']))
    assert abs(np.ptp(vertices(src.GetDefaultPrim())[:, 2])*1000 - params['cad_axial_extent_mm']) < .02
    spin = motor.GetChild('Output').GetAttribute('xformOp:rotateZ')
    assert np.allclose([spin.Get(i) for i in range(end+1)], np.linspace(0., 360*turns, end+1))
    body = motor.GetChild('Body')
    assert all(not Geo.Xformable(p).TransformMightBeTimeVarying()
               for p in (motor, body) if p.IsA(Geo.Xformable))
    pts = vertices(motor)
    framed(cam, pts, 0)
    for t in [3.5, 4.25, 5.15]:
        framed(cam, pts, (t+3*index)*FPS)
    print(name, 'fixed housing, rotating output and camera framing OK')
r = inspect(ROOT/'scenes/S288_holdout.usda')
traces = [r.GetPrimAtPath('/World/'+p+'/Output').GetAttribute('xformOp:rotateZ')
          for p in ('Measured', 'Predicted')]
assert traces[0].GetTimeSamples() == traces[1].GetTimeSamples()
assert traces[0].GetNumTimeSamples() == 215
assert abs(traces[0].Get(r.GetEndTimeCode()) - traces[1].Get(r.GetEndTimeCode())) > 1.
print('Rug, timeline, camera loop and holdout replay OK')
