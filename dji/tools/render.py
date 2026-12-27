"""Capture RTX Real-Time product views. All visibility overrides are session-only."""
from pathlib import Path
from isaacsim import SimulationApp
root=Path(__file__).resolve().parents[1]
models=['M2006_P36','M3508_P19','GM6020','Snail_2305']
size=(1600,1000)
app=SimulationApp({'headless':True,'width':size[0],'height':size[1],'renderer':'RayTracedLighting','multi_gpu':False})
try:
    import omni.usd
    import omni.replicator.core as rep
    import numpy as np
    from PIL import Image
    from pxr import UsdGeom
    ctx=omni.usd.get_context()
    assert ctx.open_stage(str(root/'studio'/'DJI_MotorStudio.usda'))
    for _ in range(30):
        app.update()
    stage=ctx.get_stage()
    stage.SetEditTarget(stage.GetSessionLayer())
    for view in ['Lineup',*models,'Wiring']:
        for model in models:
            prim=stage.GetPrimAtPath('/World/'+model)
            obj=UsdGeom.Imageable(prim)
            obj.MakeVisible() if view not in models or view==model else obj.MakeInvisible()
            cable=prim.GetChild('Harness')
            if cable:
                UsdGeom.Imageable(cable).GetVisibilityAttr().Set('inherited' if view=='Wiring' else 'invisible')
        camera='View_'+view if view in models else view
        rp=rep.create.render_product('/World/'+camera,size)
        rgb=rep.AnnotatorRegistry.get_annotator('rgb')
        rgb.attach([rp])
        for _ in range(44):
            app.update()
        rep.orchestrator.step(rt_subframes=16)
        pixels=rgb.get_data()[:,:,:3].copy()
        print(view,pixels.shape,np.percentile(pixels,[1,50,99]),flush=True)
        assert pixels.shape==(size[1],size[0],3) and pixels.std()>5
        folder=root/view/'previews' if view in models else root/'studio'/'previews'
        folder.mkdir(exist_ok=True,parents=True)
        Image.fromarray(pixels).save(folder/(view+'.png'))
        rgb.detach([rp])
        rp.destroy()
finally:
    app.close()
