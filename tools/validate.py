"""Check references, PBR bindings, dimensions and independent flange transforms."""
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdShade, UsdUtils, Gf

ROOT = Path(__file__).resolve().parents[1]
for folder, name, size, count in [('8010','GO_M8010_6',[96.5,96.5,42.3],34),
                                  ('s288','S288',[20,34,26],25)]:
    path = ROOT/folder/'usd'/(name+'.usd')
    stage = Usd.Stage.Open(str(path))
    root = stage.GetDefaultPrim()
    assert root.GetName()==name and UsdGeom.GetStageMetersPerUnit(stage)==1
    assert UsdGeom.GetStageUpAxis(stage)=='Z'
    _, assets, missing = UsdUtils.ComputeAllDependencies(str(path))
    assert assets and not missing, missing
    assert all(Path(a).parent.resolve()==path.parent.resolve() for a in assets)
    bounds = UsdGeom.BBoxCache(0,['default']).ComputeWorldBound(root).ComputeAlignedRange()
    extent = np.array(bounds.GetSize())*1000
    assert np.allclose(extent,size,atol=.015),extent
    meshes = [UsdGeom.Mesh(p) for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)]
    assert len(meshes)==count
    triangles=0
    for mesh in meshes:
        v=np.asarray(mesh.GetPointsAttr().Get())
        n=np.asarray(mesh.GetNormalsAttr().Get())
        f=np.asarray(mesh.GetFaceVertexIndicesAttr().Get()).reshape(-1,3)
        assert f.max()<len(v) and f.min()>=0 and np.isfinite(v).all()
        assert np.allclose(np.linalg.norm(n,axis=1),1,atol=1e-4)
        assert np.all(np.array(mesh.GetFaceVertexCountsAttr().Get())==3)
        a,b,c=v[f].astype(np.float64).transpose(1,0,2)
        assert np.sum(a*np.cross(b,c))>0, mesh.GetPath()
        mat=UsdShade.MaterialBindingAPI(mesh).ComputeBoundMaterial()[0]
        assert mat and mat.ComputeSurfaceSource()[0]
        uv=UsdGeom.PrimvarsAPI(mesh).GetPrimvar('st')
        if uv:
            assert len(uv.Get())==3*len(f) and np.isfinite(np.asarray(uv.Get())).all()
        triangles+=len(f)
    stage.SetEditTarget(stage.GetSessionLayer())
    rotor=root.GetChild('Output')
    rotor.GetAttribute('xformOp:rotateZ').Set(90.)
    cache=UsdGeom.XformCache()
    x=Gf.Vec3d(.005,0,0)
    assert Gf.IsClose(cache.GetLocalToWorldTransform(rotor).Transform(x),Gf.Vec3d(0,.005,0),1e-7)
    assert Gf.IsClose(cache.GetLocalToWorldTransform(root.GetChild('Body')).Transform(x),x,1e-7)
    print(f'{name}: {count} meshes, {triangles} triangles, {len(assets)} textures, {extent.round(3)} mm')
studio=str(ROOT/'MotorStudio.usda')
assert not UsdUtils.ComputeAllDependencies(studio)[2]
stage=Usd.Stage.Open(studio)
assert len([p for p in stage.Traverse() if p.IsA(UsdGeom.Camera)])==4
assert len([p for p in stage.Traverse() if p.IsA(UsdGeom.Mesh)])==59
print('Studio OK')
