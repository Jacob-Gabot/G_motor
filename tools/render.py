"""Render the four built-in cameras with Isaac Sim 6.3 in headless mode."""
from pathlib import Path
from isaacsim import SimulationApp

root = Path(__file__).resolve().parents[1]
size = (1440,900)
app = SimulationApp({'headless':True, 'width':size[0], 'height':size[1],
                     'renderer':'RayTracedLighting','multi_gpu':False})
try:
    import omni.usd
    import omni.replicator.core as rep
    from PIL import Image
    import numpy as np
    from pxr import UsdGeom
    ctx = omni.usd.get_context()
    assert ctx.open_stage(str(root/'MotorStudio.usda'))
    for _ in range(28):
        app.update()
    print('Stage loaded',ctx.get_stage().GetDefaultPrim().GetPath(),flush=True)
    (root/'previews').mkdir(exist_ok=True)
    stage=ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    for name in ['Pair','Servo','Joint','Back']:
        for motor,exclude in [('GO_M8010_6','Servo'),('S288','Joint')]:
            obj = UsdGeom.Imageable(stage.GetPrimAtPath('/World/'+motor))
            if name == exclude:
                obj.MakeInvisible()
            else:
                obj.MakeVisible()
        rp = rep.create.render_product('/World/'+name, size)
        rgb = rep.AnnotatorRegistry.get_annotator('rgb')
        rgb.attach([rp])
        for _ in range(40):
            app.update()
        rep.orchestrator.step(rt_subframes=12)
        data = rgb.get_data()[:,:,:3].copy()
        print(name,data.shape,np.percentile(data,[1,50,99]),flush=True)
        assert data.shape == (size[1],size[0],3) and data.std()>3
        Image.fromarray(data).save(root/'previews'/(name+'.png'))
        rgb.detach([rp])
        rp.destroy()
finally:
    app.close()
