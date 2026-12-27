"""Build self-contained visual components and a separate studio stage with Isaac Sim Python."""
from pathlib import Path
import sys
import numpy as np
from PIL import Image
from pxr import Usd, UsdGeom as Geo, UsdShade as Shade, UsdLux as Lux, Gf, Sdf, Vt

ROOT = Path(__file__).resolve().parents[1]
T = Sdf.ValueTypeNames
# Linear reflectance, metallic, perceptual roughness, optional tangent normal.
LOOKS = {
    'Polymer': ((.022,.024,.029), .025, .43, 'grain'),
    'Graphite': ((.008,.009,.012), .01, .36, None),
    'Contact': ((.70,.54,.29), .91, .24, None),
    'Steel': ((.48,.49,.51), .87, .32, None),
    'Frosted': ((.36,.38,.40), .04, .41, None),
    'SatinAluminium': ((.59,.615,.655), .72, .355, 'satin'),
    'Turned': ((.64,.64,.645), .91, .245, 'lathe'),
    'BlackOxide': ((.036,.036,.037), .48, .405, None),
    'Brass': ((.79,.48,.195), .91, .26, None),
    'Bearing': ((.265,.275,.29), .91, .193, None),
    'PCB': ((.013,.023,.021), .014, .6, None),
    'Backdrop': ((.385,.425,.49), 0., .62, None)
}


def normal_field(path, kind):
    # Height gradients for mould grain, bead blasting and concentric tool passes.
    n = 2048 if kind == 'lathe' else 512
    if kind == 'lathe':
        x = (np.arange(n,dtype='f')+.5)/n-.5
        r = np.hypot(x[None,:],x[:,None])
        slope = .136*np.cos(r*2*np.pi*186)
        dx,dy = slope*x[None,:]/r, slope*x[:,None]/r
    else:
        a = np.random.default_rng(2810).normal(size=(n,n))
        for _ in range(2):
            for axis in (0,1):
                a = (np.roll(a,1,axis)+2*a+np.roll(a,-1,axis))*.25
        a *= .28 if kind == 'grain' else .038
        dx,dy = [np.roll(a,1,i)-np.roll(a,-1,i) for i in (1,0)]
    if kind=='grain':
        variation = np.clip(1 + a*2.55, .46, 1.63)
    elif kind=='lathe':
        variation = 1 + .12*np.sin(r*2*np.pi*186)
    else:
        variation = 1 + 2.4*a
    multiplier = np.array({'grain':LOOKS['Polymer'][0], 'lathe':LOOKS['Turned'][0],
                           'satin':LOOKS['SatinAluminium'][0]}[kind])
    linear = variation[::-1,:,None]*multiplier
    albedo = 1.055*linear**(1/2.4)-.055
    Image.fromarray(np.rint(albedo*255).astype('uint8')).save(path.with_name(kind+'_base.png'))
    v = np.stack([dx,dy,np.ones_like(dx)],axis=-1)
    v /= np.linalg.norm(v,axis=-1,keepdims=True)
    Image.fromarray(np.rint((v[::-1]+1)*127.5).astype('uint8')).save(path)


def material(stage, parent, name, folder):
    color,metal,rough,field = LOOKS[name]
    path = parent+'/Looks/'+name
    mat = Shade.Material.Define(stage,path)
    def shader(child, ident):
        node=Shade.Shader.Define(stage,path+'/'+child)
        node.CreateIdAttr(ident)
        return node
    surf = shader('PBR','UsdPreviewSurface')
    surf.CreateInput('diffuseColor',T.Color3f).Set(Gf.Vec3f(*color))
    surf.CreateInput('metallic',T.Float).Set(metal)
    surf.CreateInput('roughness',T.Float).Set(rough)
    mat.CreateSurfaceOutput().ConnectToSource(surf.CreateOutput('surface',T.Token))
    if field:
        filename=field+'_normal.png'
        normal_field(folder/filename,field)
        reader=shader('UV','UsdPrimvarReader_float2')
        reader.CreateInput('varname',T.String).Set('st')
        tex=shader('Microstructure','UsdUVTexture')
        tex.CreateInput('file',T.Asset).Set(Sdf.AssetPath('./'+filename))
        tex.CreateInput('sourceColorSpace',T.Token).Set('raw')
        for uv in 'ST':
            tex.CreateInput('wrap'+uv,T.Token).Set('repeat')
        tex.CreateInput('scale',T.Float4).Set((2,2,2,1))
        tex.CreateInput('bias',T.Float4).Set((-1,-1,-1,0))
        tex.CreateInput('st',T.Float2).ConnectToSource(reader.CreateOutput('result',T.Float2))
        surf.CreateInput('normal',T.Normal3f).ConnectToSource(tex.CreateOutput('rgb',T.Float3))
        base=shader('Reflectance','UsdUVTexture')
        base.CreateInput('file',T.Asset).Set(Sdf.AssetPath('./'+field+'_base.png'))
        base.CreateInput('sourceColorSpace',T.Token).Set('sRGB')
        for uv in 'ST':
            base.CreateInput('wrap'+uv,T.Token).Set('repeat')
        base.CreateInput('st',T.Float2).ConnectToSource(reader.GetOutput('result'))
        surf.GetInput('diffuseColor').ConnectToSource(base.CreateOutput('rgb',T.Float3))
    return mat


def norm(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1e-16)


def mesh(stage,path,v,f,finish,mat):
    # CAD tessellation duplicates vertices on hard boundaries. Average only within each patch.
    tri=v[f]
    face=norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]))
    normals=np.zeros_like(v)
    for i in range(3):
        a,b=[norm(tri[:,j]-tri[:,i]) for j in ((i+1)%3,(i+2)%3)]
        angle=np.arccos(np.clip(np.sum(a*b,axis=1),-1.,1.))
        np.add.at(normals,f[:,i],face*angle[:,None])
    normals=norm(normals)
    obj=Geo.Mesh.Define(stage,path)
    points=Vt.Vec3fArray.FromNumpy(np.ascontiguousarray(v*.001,dtype='f'))
    obj.CreatePointsAttr(points)
    obj.CreateExtentAttr(Geo.PointBased.ComputeExtent(points))
    obj.CreateFaceVertexCountsAttr(Vt.IntArray.FromNumpy(np.full(len(f),3,np.int32)))
    obj.CreateFaceVertexIndicesAttr(Vt.IntArray.FromNumpy(f.ravel()))
    obj.CreateSubdivisionSchemeAttr('none')
    obj.CreateNormalsAttr(Vt.Vec3fArray.FromNumpy(normals.astype('f')))
    obj.SetNormalsInterpolation('vertex')
    obj.CreateDisplayColorAttr([Gf.Vec3f(*LOOKS[finish][0])])
    field=LOOKS[finish][3]
    if field:
        axis=np.abs(face).argmax(1)
        uv=np.zeros((len(f),3,2))
        for i,axes in enumerate([(1,2),(2,0),(0,1)]):
            uv[axis==i]=tri[axis==i][:,:,axes]
        uv=uv/{'grain':18.,'satin':18.,'lathe':60.}[field]+.5
        pv=Geo.PrimvarsAPI(obj).CreatePrimvar('st',T.TexCoord2fArray,'faceVarying')
        pv.Set(Vt.Vec2fArray.FromNumpy(uv.reshape(-1,2).astype('f')))
    Shade.MaterialBindingAPI.Apply(obj.GetPrim()).Bind(mat)


def new_stage(file,root):
    stage=Usd.Stage.CreateNew(str(file))
    Geo.SetStageMetersPerUnit(stage,1.)
    Geo.SetStageUpAxis(stage,Geo.Tokens.z)
    default=Geo.Xform.Define(stage,root).GetPrim()
    stage.SetDefaultPrim(default)
    Geo.Scope.Define(stage,root+'/Looks')
    return stage


MODELS={'8010':'GO_M8010_6','s288':'S288'}


def motor(source,model):
    name=MODELS[model]
    parent='/'+name
    folder=ROOT/model/'usd'
    folder.mkdir(parents=True,exist_ok=True)
    stage=new_stage(folder/(name+'.usd'),parent)
    stage.GetDefaultPrim().SetMetadata('kind','component')
    Geo.Xform.Define(stage,parent+'/Body')
    Geo.Xform.Define(stage,parent+'/Output').AddRotateZOp().Set(0.)
    mats={}
    with np.load(source/(model+'.npz')) as data:
        for key in data.files:
            if not key.endswith('_v'):
                continue
            group,part,finish=key[:-2].split('__')
            if finish not in mats:
                mats[finish]=material(stage,parent,finish,folder)
            mesh(stage,f'{parent}/{group}/{part}',data[key],data[key[:-1]+'f'],finish,mats[finish])
    stage.GetRootLayer().Save()


def aim(prim,eye,target):
    xf=Gf.Matrix4d().SetLookAt(Gf.Vec3d(*eye),Gf.Vec3d(*target),Gf.Vec3d(0,0,1)).GetInverse()
    prim.AddTransformOp().Set(xf)


def studio():
    stage=new_stage(ROOT/'MotorStudio.usda','/World')
    stage.SetStartTimeCode(0)
    stage.SetEndTimeCode(240)
    # The root interface is metres. Orientations and studio props live only in this layer.
    for model,xyz,angle in [('8010',(-.023,0,.04825),-24),('s288',(.065,-.025,.0245),-28)]:
        name=MODELS[model]
        obj=Geo.Xform.Define(stage,'/World/'+name)
        obj.GetPrim().GetReferences().AddReference(f'./{model}/usd/{name}.usd')
        obj.AddTranslateOp().Set(xyz)
        obj.AddRotateXYZOp().Set((90,0,angle))
    floor=Geo.Cube.Define(stage,'/World/Ground')
    floor.CreateSizeAttr(1)
    floor.AddTranslateOp().Set((0,0,-.005))
    floor.AddScaleOp().Set((8,8,.01))
    Shade.MaterialBindingAPI.Apply(floor.GetPrim()).Bind(material(stage,'/World','Backdrop',ROOT))
    dome=Lux.DomeLight.Define(stage,'/World/Sky')
    dome.CreateIntensityAttr(340)
    dome.CreateColorAttr((.88,.93,1))
    for name,eye,w,h,energy,tint in [
        ('Bounce',(-.26,-.215,.045),.185,.134,3250,(1.,.99,.965)),
        ('Key',(-.19,-.22,.27),.235,.16,5600,(1.,.96,.90)),
        ('Rim',(.09,.13,.23),.29,.085,6800,(.82,.89,1.)),
        ('Strip',(.24,-.14,.135),.063,.235,3850,(.91,.95,1.))]:
        light=Lux.RectLight.Define(stage,'/World/'+name)
        light.CreateWidthAttr(w)
        light.CreateHeightAttr(h)
        light.CreateIntensityAttr(energy)
        light.CreateColorAttr(tint)
        aim(light,eye,(0,0,.04))
    for name,eye,target,focal in [
        ('Pair',(.008,-.392,.172),(.002,0,.043),71),
        ('Servo',(.071,-.168,.066),(.065,-.025,.017),66),
        ('Joint',(-.008,-.304,.15),(-.023,0,.048),61),
        ('Back',(-.112,.357,.18),(.002,0,.043),67)]:
        cam=Geo.Camera.Define(stage,'/World/'+name)
        cam.CreateClippingRangeAttr((.001,100))
        cam.CreateHorizontalApertureAttr(36.)
        cam.CreateVerticalApertureAttr(22.5)
        cam.CreateFocalLengthAttr(focal)
        cam.CreateFocusDistanceAttr(float(np.linalg.norm(np.subtract(eye,target))))
        aim(cam,eye,target)
    stage.GetRootLayer().customLayerData={'cameraSettings':{'boundCamera':'/World/Pair'}}
    stage.GetRootLayer().Save()


if __name__=='__main__':
    if len(sys.argv)>1:
        for model in MODELS:
            motor(Path(sys.argv[1]),model)
    studio()
