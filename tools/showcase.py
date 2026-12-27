"""Compose a 24-second, seamless product tour in metres, using relative USD references."""
from pathlib import Path
import numpy as np
from pxr import Gf, Usd, UsdGeom as Geo, UsdLux as Lux

ROOT = Path(__file__).resolve().parents[1]
SCENE = ROOT / 'scenes' / 'G_motor_showcase.usda'
FPS, SECONDS = 24, 24
# name, folder, X in mm, forward tilt, yaw, turns per loop, camera elevation
MOTORS = [
    ('S288', 's288', -181, 55, -24, 10, 32),
    ('M3508_P19', 'dji/M3508_P19', -125, 0, -16, 11, 24),
    ('GO_M8010_6', '8010', -39, 22, -6, 7, 48),
    ('GM6020', 'dji/GM6020', 64, 0, 9, 8, 37),
    ('M2006_P36', 'dji/M2006_P36', 138, 0, 20, 13, 25),
    ('Snail_2305', 'dji/Snail_2305', 183, 0, 27, 14, 34),
]


def vertices(root):
    cache = Geo.XformCache()
    chunks = []
    for p in Usd.PrimRange(root, Usd.TraverseInstanceProxies()):
        if p.IsA(Geo.Mesh) and Geo.Imageable(p).ComputeVisibility() != 'invisible':
            matrix = np.array(cache.GetLocalToWorldTransform(p))
            chunks.append(np.asarray(Geo.Mesh(p).GetPointsAttr().Get()) @ matrix[:3, :3] + matrix[3, :3])
    return np.vstack(chunks)


def look(eye, target):
    return Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye), Gf.Vec3d(*target), Gf.Vec3d(0, 0, 1)).GetInverse()


def lights(stage):
    sky = Lux.DomeLight.Define(stage, '/World/Sky')
    sky.CreateIntensityAttr(340)
    sky.CreateColorAttr((.92, .96, 1))
    for key, xyz, w, h, power, rgb in [
        ('Key', (-.33, -.31, .33), .25, .48, 4900, (1, .94, .86)),
        ('Rim', (.04, .27, .34), .61, .15, 6800, (.81, .91, 1)),
        ('Top', (0, -.04, .53), .51, .25, 2300, (1, 1, 1)),
        ('Strip', (.36, -.19, .17), .12, .44, 4250, (.89, .95, 1))]:
        lamp = Lux.RectLight.Define(stage, '/World/' + key)
        lamp.CreateIntensityAttr(power)
        lamp.CreateWidthAttr(w)
        lamp.CreateHeightAttr(h)
        lamp.CreateColorAttr(rgb)
        lamp.AddTransformOp().Set(look(xyz, (0, 0, .04)))


def camera(stage, name):
    cam = Geo.Camera.Define(stage, '/World/' + name)
    cam.CreateHorizontalApertureAttr(.36)
    cam.CreateVerticalApertureAttr(.2025)
    cam.CreateClippingRangeAttr((.001, 100.))
    cam.CreateFocalLengthAttr(.60)
    cam.CreateFStopAttr(24.)  # 60 mm lens in a metre stage.
    return cam.AddTransformOp(), cam.CreateFocusDistanceAttr()


def view(points, yaw, elevation, pad, focus_offset=0.):
    # Fit the projected silhouette, including the offset servo flange and rear shafts.
    a, b = np.deg2rad([yaw, elevation])
    direction = np.array([np.sin(a)*np.cos(b), -np.cos(a)*np.cos(b), np.sin(b)])
    basis = np.array(look(direction, (0., 0., 0.)))[:3, :3]
    q = points @ basis.T
    mid = (q.min(axis=0) + q.max(axis=0)) * .5
    q -= mid
    slope = np.array([36., 20.25]) / 120.
    dist = (q[:, 2, None] + np.abs(q[:, :2])*pad/slope).max()
    return np.r_[mid @ basis, yaw, elevation, dist, focus_offset]


def pose(data):
    target, a, b, dist = data[:3], *np.deg2rad(data[3:5]), data[5]
    delta = np.array([np.sin(a)*np.cos(b), -np.cos(a)*np.cos(b), np.sin(b)])
    return look(target + dist * delta, target), float(dist - data[6])


def compose():
    stage = Usd.Stage.CreateNew(str(SCENE))
    Geo.SetStageMetersPerUnit(stage, 1.)
    Geo.SetStageUpAxis(stage, Geo.Tokens.z)
    stage.SetDefaultPrim(Geo.Xform.Define(stage, '/World').GetPrim())
    stage.SetFramesPerSecond(FPS)
    stage.SetTimeCodesPerSecond(FPS)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(FPS * SECONDS)
    rug = Geo.Xform.Define(stage, '/World/Rug').GetPrim()
    rug.GetReferences().AddReference('./rug/sm_textileDecor_rug_a01_01.usda')
    carpet = vertices(rug)
    lights(stage)
    detail, all_points = [], []
    for i, (name, folder, xmm, tilt, yaw, turns, elev) in enumerate(MOTORS):
        xf = Geo.Xform.Define(stage, '/World/' + name)
        p = xf.GetPrim()
        p.GetReferences().AddReference(f'../{folder}/usd/{name}.usd')
        if p.GetChild('Harness'):
            Geo.Imageable(p.GetChild('Harness')).MakeInvisible()
        shift = xf.AddTranslateOp()
        shift.Set((0., 0., 0.))
        xf.AddRotateXYZOp().Set((tilt, 0, yaw))
        x = xmm / 1000.
        y = np.sqrt(.247**2 - x*x) - .224
        pts = vertices(p)
        near = carpet[(np.abs(carpet[:, 0]-x)<.06) & (np.abs(carpet[:, 1]-y)<.06), 2]
        z = float(near.max() + .001 - pts[:, 2].min())
        shift.Set((x, y, z))
        pts += (x, y, z)
        all_points.append(pts)
        spin = p.GetChild('Output').GetAttribute('xformOp:rotateZ')
        spin.Set(0., 0)
        spin.Set(float(360 * turns), FPS * SECONDS)
        start = 3.5 + i * 3.0
        for t, offset in [(start, -6), (start+1.65, 6)]:
            # Offset the focus plane towards the visible front face in macro views.
            focus_offset = (.012, .014, .021, .023, .010, .005)[i]
            detail.append((t, view(pts, yaw*.65 + offset, elev, 1.32, focus_offset)))
    wide = view(np.vstack(all_points), 0., 48., 1.16)
    keys = [(0., wide), (1.6, wide), *detail, (22.4, wide), (24., wide)]
    for label in ['Overview', 'Tour']:
        matrix, focus = camera(stage, label)
        xf, distance = pose(wide)
        matrix.Set(xf)
        focus.Set(distance)
    for frame in range(FPS * SECONDS + 1):
        t = frame / FPS
        for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
            if t0 <= t <= t1:
                u = (t-t0) / (t1-t0)
                weight = u*u*(3-2*u)
                data = (1-weight)*v0 + weight*v1
                # Pull back slightly while travelling between adjacent products.
                data[5] += np.linalg.norm(v1[:3]-v0[:3]) * 1.8*weight*(1-weight)
                xf, distance = pose(data)
                matrix.Set(xf, frame)
                focus.Set(distance, frame)
                break
    stage.GetRootLayer().customLayerData = {'cameraSettings': {'boundCamera': '/World/Tour'}}
    stage.GetRootLayer().Save()


if __name__ == '__main__':
    compose()
