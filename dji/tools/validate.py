"""Standalone checks for the DJI collection. No Kit/GPU needed."""
from pathlib import Path
import numpy as np
from pxr import Usd,UsdGeom,UsdUtils,UsdShade,Gf
from PIL import Image

root=Path(__file__).resolve().parents[1]
models={'M2006_P36':(64.8,36,'D_Shaft'),'M3508_P19':(98.4,41,'D_Shaft'),
        'GM6020':(45.0,12,'RotorCan'),'Snail_2305':(28.2,10,'SlottedBell')}
def inspect_stage(file):
    st=Usd.Stage.Open(str(file))
    assert st and st.GetDefaultPrim() and UsdGeom.GetStageUpAxis(st)=='Z'
    assert UsdGeom.GetStageMetersPerUnit(st)==1
    _,assets,errors=UsdUtils.ComputeAllDependencies(str(file))
    assert assets and not errors,errors
    for path in assets:
        assert Path(path).parent.resolve().is_relative_to(root)
        if file.suffix=='.usd':
            assert Path(path).parent.resolve()==file.parent.resolve()
        with Image.open(path) as im:
            im.verify()
    return st

for name,(height,count,rotating) in models.items():
    stage=inspect_stage(root/name/'usd'/(name+'.usd'))
    component=stage.GetDefaultPrim()
    assert component.GetName()==name
    meshlist=[UsdGeom.Mesh(p) for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
    assert len(meshlist)==count
    triangles=0
    for mesh in meshlist:
        v=np.array(mesh.GetPointsAttr().Get())
        n=np.array(mesh.GetNormalsAttr().Get())
        faces=np.array(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        assert np.isfinite(v).all() and faces.min()>=0 and faces.max()<len(v)
        assert np.allclose(np.linalg.norm(n,axis=1),1,atol=1e-4),mesh.GetPath()
        assert np.all(np.asarray(mesh.GetFaceVertexCountsAttr().Get())==3)
        a,b,c=v[faces].astype(np.float64).transpose(1,0,2)
        if not mesh.GetDoubleSidedAttr().Get():
            assert np.sum(a*np.cross(b,c))>0,mesh.GetPath()
        mat=UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0]
        assert mat and mat.ComputeSurfaceSource()[0]
        uv=UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st')
        if uv:
            assert len(uv.Get())==3*len(faces) and np.isfinite(np.asarray(uv.Get())).all()
        triangles+=len(faces)
    box=UsdGeom.BBoxCache(0,['default']).ComputeWorldBound(component).ComputeAlignedRange()
    assert abs(box.GetMin()[2])<1e-6 and abs(box.GetSize()[2]*1000-height)<.01,box
    stage.SetEditTarget(stage.GetSessionLayer())
    rotor=component.GetChild('Output')
    rotor.GetAttribute('xformOp:rotateZ').Set(90.)
    cache=UsdGeom.XformCache()
    x=Gf.Vec3d(.005,0,0)
    assert Gf.IsClose(cache.GetLocalToWorldTransform(rotor.GetChild(rotating)).Transform(x),Gf.Vec3d(0,.005,0),1e-7)
    for group in ['Body','Harness']:
        node=component.GetChild(group)
        if group=='Harness' and name=='GM6020':
            continue
        assert node and Gf.IsClose(cache.GetLocalToWorldTransform(node).Transform(x),x,1e-7)
    print(name,count,'meshes',triangles,'triangles',height,'mm')
studio=inspect_stage(root/'studio'/'DJI_MotorStudio.usda')
assert len([p for p in studio.Traverse() if p.IsA(UsdGeom.Camera)])==6
assert len([p for p in studio.Traverse() if p.IsA(UsdGeom.Mesh)])==sum(i[1] for i in models.values())
for name in [*models,'Wiring','Lineup']:
    folder=root/(name if name in models else 'studio')
    pixels=np.asarray(Image.open(folder/'previews'/(name+'.png')))
    assert pixels.shape==(1000,1600,3) and pixels.std()>5
print('Studio and six previews OK')
