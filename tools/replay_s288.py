"""Bake one held-out braking trace and its prediction into a portable USD comparison."""
import argparse
import json
import sys
import numpy as np
from pxr import Usd, UsdGeom as Geo, UsdLux as Lux
from showcase import ROOT, look

DATA = ROOT / 's288/data'
sys.path.insert(0, str(DATA / 'real2sim'))
import fit


def replay(motor, output):
    models = json.loads((DATA/'real2sim/results.json').read_text())['braking']
    model = models[str(motor)]
    assert model['trials']['12.0']['holdout']
    groups = dict(fit.read_groups(DATA/'S288_BRAKING.csv', ('stage_rad_s', 'motor_id')))
    trial = fit.trajectory(groups[(12., motor)])
    send, receive, command, _, measured, _ = trial
    pars = [model[k] for k in ('effective_inertia_kg_m2', 'viscous_damping_nm_s_rad',
                               'torque_lag_s', 'effective_delay_s')]
    _, predicted = fit.replay(pars, trial)
    brake = send[np.flatnonzero(command)[-1] + 1]
    stage = Usd.Stage.CreateNew(str(output))
    stage.SetDefaultPrim(Geo.Xform.Define(stage, '/World').GetPrim())
    Geo.SetStageMetersPerUnit(stage, 1.)
    Geo.SetStageUpAxis(stage, Geo.Tokens.z)
    # Four times slower than wall time. Use the original, irregular feedback timestamps.
    scale = 4 * 60
    stage.SetFramesPerSecond(60)
    stage.SetTimeCodesPerSecond(60)
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(float(np.ceil(receive[-1]*scale)))
    for key, trace, x, color in [
        ('Measured', measured, -.020, (.0, .68, .56)),
        ('Predicted', predicted, .020, (1., .28, .04))]:
        servo = Geo.Xform.Define(stage, '/World/' + key)
        servo.GetPrim().GetReferences().AddReference('../s288/usd/S288.usd')
        servo.AddTranslateOp().Set((x, .0075, .014))
        angle = servo.GetPrim().GetChild('Output').GetAttribute('xformOp:rotateZ')
        for t, degrees in zip(receive, np.rad2deg(trace - measured[0])):
            angle.Set(float(degrees), float(scale*t))
        # An index on each moving flange breaks its six-fold visual symmetry.
        mark = Geo.Cube.Define(stage, f'/World/{key}/Output/Index')
        mark.CreateSizeAttr(1.)
        mark.AddTranslateOp().Set((0., .0045, .01316))
        mark.AddScaleOp().Set((.0011, .005, .0003))
        mark.CreateDisplayColorAttr([color])
    plane = Geo.Cube.Define(stage, '/World/Background')
    plane.CreateSizeAttr(1.)
    plane.AddTranslateOp().Set((0., 0., -.005))
    plane.AddScaleOp().Set((.3, .3, .01))
    plane.CreateDisplayColorAttr([(.23, .27, .31)])
    sky = Lux.DomeLight.Define(stage, '/World/Fill')
    sky.CreateIntensityAttr(550)
    key = Lux.RectLight.Define(stage, '/World/Key')
    key.CreateIntensityAttr(4800)
    key.CreateWidthAttr(.15)
    key.CreateHeightAttr(.11)
    key.AddTransformOp().Set(look((-.06, -.06, .1), (0., 0., .02)))
    cam = Geo.Camera.Define(stage, '/World/Comparison')
    cam.CreateHorizontalApertureAttr(.36)
    cam.CreateVerticalApertureAttr(.2025)
    cam.CreateFocalLengthAttr(.60)
    cam.CreateClippingRangeAttr((.001, 10.))
    cam.AddTranslateOp().Set((0., 0., .167))
    stage.GetRootLayer().customLayerData = {
        'cameraSettings': {'boundCamera': '/World/Comparison'},
        'motorID': motor, 'brakeTimeCode': float(brake*scale), 'playbackRate': .25}
    stage.GetRootLayer().Save()
    print(f'ID {motor}, braking begins at frame {brake*scale:.2f}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--motor', type=int, choices=range(5), default=0)
    replay(parser.parse_args().motor, ROOT/'scenes/S288_holdout.usda')
