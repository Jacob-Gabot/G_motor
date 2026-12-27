"""Compose four motor references at 1:1 scale with studio-only lighting."""
from build import ROOT,MODELS,Geo,usd,Lux,Gf,Shade
import numpy as np

poses=[(-.087,-.011,0,-15),(-.036,.013,0,-13),(.030,-.006,0,-12),(.091,-.025,0,-22)]
stage=usd.new_stage(ROOT/'studio'/'DJI_MotorStudio.usda','/World')
stage.SetStartTimeCode(0)
stage.SetEndTimeCode(240)
for name,(x,y,z,yaw) in zip(MODELS,poses):
    obj=Geo.Xform.Define(stage,'/World/'+name)
    obj.GetPrim().GetReferences().AddReference(f'../{name}/usd/{name}.usd')
    obj.AddTranslateOp().Set((x,y,z))
    obj.AddRotateZOp().Set(yaw)
    harness=stage.GetPrimAtPath('/World/'+name+'/Harness')
    if harness:
        Geo.Imageable(harness).MakeInvisible()
floor=Geo.Cube.Define(stage,'/World/Plinth')
floor.AddTranslateOp().Set((0,0,-.005))
floor.CreateSizeAttr(1)
floor.AddScaleOp().Set((6,6,.01))
usd.LOOKS['Backdrop']=((.34,.382,.45),0.,.58,None)
Shade.MaterialBindingAPI.Apply(floor.GetPrim()).Bind(usd.material(stage,'/World','Backdrop',ROOT))
sky=Lux.DomeLight.Define(stage,'/World/Sky')
sky.CreateIntensityAttr(370)
sky.CreateColorAttr((.9,.94,1))
for key,origin,w,h,power,col in [
    ('Left',(-.21,-.205,.17),.13,.32,5100,(1.,.97,.92)),
    ('Back',(.05,.17,.21),.4,.11,7500,(.84,.92,1.)),
    ('Top',(.0,-.015,.36),.33,.195,2600,(1.,1.,1.)),
    ('Strip',(.23,-.13,.095),.065,.26,4900,(.9,.96,1.))]:
    light=Lux.RectLight.Define(stage,'/World/'+key+'Softbox')
    light.CreateIntensityAttr(power)
    light.CreateWidthAttr(w)
    light.CreateHeightAttr(h)
    light.CreateColorAttr(col)
    usd.aim(light,origin,(0,0,.042))
def camera(name,eye,at,focal):
    cam=Geo.Camera.Define(stage,'/World/'+name)
    cam.CreateHorizontalApertureAttr(36)
    cam.CreateVerticalApertureAttr(22.5)
    cam.CreateClippingRangeAttr((.001,100.))
    cam.CreateFocalLengthAttr(focal)
    cam.CreateFocusDistanceAttr(float(np.linalg.norm(np.subtract(eye,at))))
    usd.aim(cam,eye,at)
camera('Lineup',(.028,-.455,.218),(.003,0,.039),68)
camera('Wiring',(.115,-.352,.435),(.001,.053,.026),58)
for name,(x,y,z,yaw),(dx,dy,dz,mid,focal) in zip(MODELS,poses,[
        (.007,-.20,.085,.032,58),(.017,-.288,.132,.049,56),(.012,-.237,.14,.021,67),(.006,-.105,.088,.012,66)]):
    camera('View_'+name,(x+dx,y+dy,dz),(x,y,mid),focal)
stage.GetRootLayer().customLayerData={'cameraSettings':{'boundCamera':'/World/Lineup'}}
stage.GetRootLayer().Save()
