"""Author DJI visual components. Uses shared USD primitives from the demo tools."""
from pathlib import Path
import sys,math
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from pxr import Usd,UsdGeom as Geo,UsdShade as Shade,UsdLux as Lux,Sdf,Gf,Vt
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent/'tools'))
import build_usd as usd

MODELS=['M2006_P36','M3508_P19','GM6020','Snail_2305']
T=Sdf.ValueTypeNames
# radius and axial interval for each cylindrical print in mm
PRINT={'Mark2006':(12.2,22.8,47.8),'Mark3508':(21,35.1,61.1),
       'Mark6020':(33.35,14.1,37.6),'PortLabels':(33.35,1,15),
       'MarkSnail':(14.5,7.8,15.5),'Crown':(31,0,62)}
usd.LOOKS.update({
 'Anodized':((.024,.026,.031),.57,.37,None),
 'Amber':((.92,.36,.025),.02,.32,None),
 'Ivory':((.69,.71,.69),.01,.37,None),
 'Red':((.68,.035,.022),.02,.43,None),
 'Blue':((.024,.28,.71),.03,.42,None),
 'Cable':((.011,.012,.015),.01,.46,None),
 'Copper':((.85,.268,.071),.83,.22,None),
 'PCB':((.012,.016,.016),.04,.57,None),
 'Steel':((.61,.64,.69),.92,.215,None),
 **{k:((.025,.027,.032),.56,.365,None) for k in PRINT}
})

def print_map(name,folder):
    # Analytic surface coordinates and typographic masks, no photographic textures.
    radius,lo,hi=PRINT[name]
    flat=name=='Crown'
    width=2*radius*(1 if flat else math.pi)
    px=2048/width
    h=round((hi-lo)*px)
    canvas=Image.new('L',(2048,h))
    d=ImageDraw.Draw(canvas)
    def xy(x,y):
        return round(1024+x*px),round((hi-y)*px)
    def text(x,y,label,size,face='Regular',level=234):
        font=ImageFont.truetype('/usr/share/fonts/truetype/lato/Lato-'+face+'.ttf',max(1,round(size*px)))
        d.text(xy(x,y),label,font=font,anchor='mm',fill=level)
    def line(coords,thick=.10,level=165):
        d.line([xy(*p) for p in coords],fill=level,width=max(1,round(thick*px)))
    def rm(y,w):
        # Small two-part silkscreen on the cylinder.
        def polygon(ps):
            d.polygon([xy(x*w,y+v*w) for x,v in ps],fill=245)
        polygon([(-.50,.39),(.13,.39),(.29,.36),(.40,.27),(.40,.14),(.32,.05),
                 (.17,.015),(.47,-.28),(.19,-.28),(-.10,.015),(-.22,.015),
                 (-.33,-.28),(-.53,-.28),(-.35,.15),(.12,.15),(.18,.18),(.16,.235),(-.30,.235)])
        polygon([(-.12,-.17),(.08,-.17),(.25,-.35),(.09,-.35),(.16,-.47)])
        text(0,y-w*.68,'ROBOMASTER',w*.212,'HeavyItalic')
    if name in ('Mark2006','Mark3508'):
        # The gearheads already carry raised CAD lettering. Reserve a solid ink swatch.
        d.rectangle((976,8,1072,58),fill=244)
    elif name=='Mark6020':
        text(0,28.3,'GM6020',11.4,'Light',188)
        text(0,20.6,'MADE IN CHINA    WWW.ROBOMASTER.COM',1.93,'Regular',186)
    elif name=='PortLabels':
        for x,t in [(-10.3,'CAN'),(0,'24V'),(10.3,'PWM')]:
            text(x,3.54,t,1.67,'Regular',205)
    elif name=='Crown':
        for start,end in [(0,9),(26,70),(85,190),(206,249),(291,310),(326,360)]:
            line([(20*math.cos(a),31+20*math.sin(a)) for a in np.deg2rad(np.linspace(start,end,120))],.135)
        text(0,56.3,'GM6020',3.36,'Light',187)
        rm(11.2,9.4)
    elif name=='MarkSnail':
        for offset in [0,math.pi*radius]:
            for j in [-1,0,1]:
                x=offset+j*width
                line([(x-21,14.56),(x+21,14.56),(x+18.7,8.85),(x-18.7,8.85),(x-21,14.56)],.09,150)
            if not offset:
                text(2.2,11.7,'SNAIL',3.8,'Medium')
                theta=np.linspace(0,3.8*math.pi,88)
                line([(-6.55+.116*a*math.cos(a),11.5+.116*a*math.sin(a)) for a in theta],.24,219)
                line([(-7.6,11.1),(-8.15,12.73),(-8.48,13.23)],.24,219)
                line([(-7.87,12.4),(-7.54,13.15)],.19,219)
                for i in range(3):
                    line([(-5.24,11.92-i*.4),(-4.44+.28*abs(i-1),11.78-i*.35)],.13,211)
            else:
                for x in (-offset,offset):
                    text(x,11.7,'2305',3.9,'Medium')
    a=np.asarray(canvas,dtype='f')/255
    rng=np.random.default_rng(604)
    grain=rng.normal(0,1,a.shape).astype('f')
    base=(1+grain[:,:,None]*.045)*np.array(usd.LOOKS[name][0],dtype='f')
    silver=np.array([.66,.657,.645] if name!='MarkSnail' else [.88,.685,.455],dtype='f')
    color=base+(silver-base)*a[:,:,None]
    rgb=np.clip((1.055*color**(1/2.4)-.055)*255,0,255).round().astype('uint8')
    Image.fromarray(rgb).save(folder/(name+'_base.png'))
    normal=np.stack([np.gradient(grain,axis=1)*.028,np.gradient(grain,axis=0)*.028,np.ones_like(a)],axis=2)
    Image.fromarray(np.rint((usd.norm(normal)+1)*127.5).astype('uint8')).save(folder/(name+'_normal.png'))

def marked_material(stage,root,name,folder):
    mat=usd.material(stage,root,name,folder)
    print_map(name,folder)
    surf=mat.ComputeSurfaceSource()[0]
    def node(child,ident):
        n=Shade.Shader.Define(stage,mat.GetPath().AppendChild(child))
        n.CreateIdAttr(ident)
        return n
    uv=node('UV','UsdPrimvarReader_float2')
    uv.CreateInput('varname',T.String).Set('st')
    out=uv.CreateOutput('result',T.Float2)
    for kind,slot,space in [('base','diffuseColor','sRGB'),('normal','normal','raw')]:
        tex=node(kind,'UsdUVTexture')
        tex.CreateInput('file',T.Asset).Set(Sdf.AssetPath('./'+name+'_'+kind+'.png'))
        tex.CreateInput('sourceColorSpace',T.Token).Set(space)
        tex.CreateInput('st',T.Float2).ConnectToSource(out)
        tex.CreateInput('wrapS',T.Token).Set('repeat')
        tex.CreateInput('wrapT',T.Token).Set('clamp')
        if slot=='normal':
            tex.CreateInput('scale',T.Float4).Set((2,2,2,1))
            tex.CreateInput('bias',T.Float4).Set((-1,-1,-1,0))
        surf.CreateInput(slot,T.Color3f if slot=='diffuseColor' else T.Normal3f).ConnectToSource(tex.CreateOutput('rgb',T.Float3))
    return mat

def apply_uv(mesh,v,f,finish):
    radius,lo,hi=PRINT[finish]
    tri=v[f]
    x,y,z=tri.transpose(2,0,1)
    if finish=='Crown':
        u=x/62+.5
        t=y/62+.5
        t[np.min(z,axis=1)<43.49]=.005
    else:
        u=np.arctan2(x,-y)/(2*np.pi)+.5
        u+=np.where((np.ptp(u,axis=1)>.5)[:,None] & (u<.5),1.,0.)
        t=(z-lo)/(hi-lo)
        # Keep the printing on the exterior only, away from the end faces.
        off=np.min(np.hypot(x,y),axis=1)<radius-.05
        t[off]=.009
        if finish in ('Mark2006','Mark3508'):
            # Use local CAD relief, including the back, rather than overprinting a second logo.
            ink=np.max(np.hypot(x,y),axis=1)>radius+(.04 if finish=='Mark2006' else .005)
            u=np.where(ink[:,None],.50,.19)+.001*(u-.5)
            t=np.where(ink[:,None],.948 if finish=='Mark2006' else .926,.5)+.001*(t-.5)
    coords=np.stack([u,t],axis=2).reshape(-1,2).astype('f')
    Geo.PrimvarsAPI(mesh).CreatePrimvar('st',T.TexCoord2fArray,'faceVarying').Set(Vt.Vec2fArray.FromNumpy(coords))

def motor(path,name):
    root='/'+name
    folder=ROOT/name/'usd'
    folder.mkdir(exist_ok=True,parents=True)
    stage=usd.new_stage(folder/(name+'.usd'),root)
    stage.GetDefaultPrim().SetMetadata('kind','component')
    Geo.Xform.Define(stage,root+'/Body')
    Geo.Xform.Define(stage,root+'/Output').AddRotateZOp().Set(0.)
    mats={}
    with np.load(path/(name+'.npz')) as data:
        for key in data.files:
            if not key.endswith('_v'):
                continue
            group,part,finish=key[:-2].split('__')
            if group=='Harness':
                Geo.Xform.Define(stage,root+'/Harness')
            if finish not in mats:
                fn=marked_material if finish in PRINT else usd.material
                mats[finish]=fn(stage,root,finish,folder)
            prim=f'{root}/{group}/{part}'
            v,f=data[key],data[key[:-1]+'f']
            usd.mesh(stage,prim,v,f,finish,mats[finish])
            if part.startswith('PlugShell'):
                Geo.Mesh.Get(stage,prim).CreateDoubleSidedAttr(True)
            if finish in PRINT:
                apply_uv(Geo.Mesh.Get(stage,prim),v,f,finish)
    stage.GetRootLayer().Save()
    print(name,flush=True)

if __name__=='__main__':
    for name in sys.argv[2:] or MODELS:
        motor(Path(sys.argv[1]),name)
