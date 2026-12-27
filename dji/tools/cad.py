"""Tessellate the four RoboMaster reference models in millimetres (CadQuery 2.8)."""
from pathlib import Path
import sys
import numpy as np
import cadquery as cq
from OCP.BRepMesh import BRepMesh_IncrementalMesh

src=Path(sys.argv[1])
dest=Path(sys.argv[2])
dest.mkdir(exist_ok=True,parents=True)
parts={}
Z=(0,0,1)
O=(0,0,0)

def rz(obj, angle):
    return obj.rotate(O,Z,angle)

def put(group,name,mat,shape):
    if isinstance(shape,cq.Workplane):
        shape=shape.val()
    assert shape.isValid() or name.startswith('PlugShell'),name
    BRepMesh_IncrementalMesh(shape.wrapped,.010,False,.145,True)
    points,faces=shape.tessellate(.5,.145)
    v=np.array([p.toTuple() for p in points])
    f=np.array(faces,dtype=np.int32)
    a,b,c=v[f].transpose(1,0,2)
    ok=np.linalg.norm(np.cross(b-a,c-a),axis=1)>1e-10
    f=f[ok]
    if np.sum(a*np.cross(b,c)) < 0:
        f=f[:,[0,2,1]]
    ids,idx=np.unique(f.ravel(),return_inverse=True)
    store(group,name,mat,v[ids],idx.reshape(-1,3))

def store(group,name,mat,v,f):
    key=f'{group}__{name}__{mat}'
    assert key+'_v' not in parts
    parts[key+'_v']=np.array(v,dtype=np.float64)
    parts[key+'_f']=np.array(f,dtype=np.int32)

def save(name):
    np.savez(dest/(name+'.npz'),**parts)
    print(name,len(parts)//2,sum(len(v) for k,v in parts.items() if k.endswith('_f')),flush=True)
    parts.clear()

def block(x,y,z,l,w,h):
    return cq.Workplane().box(l,w,h).translate((x,y,z)).val()

def cyl(r,z0,z1):
    return cq.Solid.makeCylinder(r,z1-z0,(0,0,z0))

def gm():
    solids=cq.importers.importStep(str(src/'GM6020.stp')).solids().vals()
    assert len(solids)==14
    # Parts 2 and 12 are coincident design envelopes. Keep a single outer skin.
    # Remove its hidden centre so the real shaft bore and screw holes remain clear.
    for i,part in enumerate(solids):
        if i in (12,7):
            continue
        obj=rz(part.translate((0,0,118.54785639)),120 if i>=3 else 110)
        if i==2:
            obj=obj.cut(cyl(32.37,13,39))
        name,mat={0:('RotorFace','Crown'),1:('HollowShaft','Steel'),2:('RotorCan','Mark6020'),
            3:('Indicator','Frosted'),4:('PowerContactA','Brass'),5:('TerminalA','Brass'),
            6:('PowerPort','Amber'),8:('PowerContactB','Brass'),9:('TerminalB','Brass'),
            10:('SignalPortA','Ivory'),11:('SignalPortB','Ivory'),13:('Base','PortLabels')}[i]
        put('Output' if i<=2 else 'Body',name,mat,obj)
    save('GM6020')

def m3508():
    stage=cq.importers.importStep(str(src/'M3508.stp'))
    solids=stage.solids().vals()
    assert len(solids)==24
    b=solids[12].BoundingBox().center
    z0=solids[7].BoundingBox().zmin
    for i,part in enumerate(solids):
        obj=rz(part.translate((-b.x,-b.y,-z0)),162.55)
        name,mat={3:('EncoderSocket','Graphite'),7:('MotorHousing','Anodized'),
          8:('StrainRelief','Graphite'),9:('Circlip','Bearing'),11:('D_Shaft','Steel'),
          12:('EndPlate','SatinAluminium'),17:('Gearhead','Mark3508')}.get(i,(f'Fastener_{i}','BlackOxide'))
        if i in (4,5,6):
            name,mat=f'Phase_{i-3}', 'Cable'
        if i in (14,15,16,19,20,21,23):
            name,mat=f'Bearing_{i}','Bearing'
        put('Output' if i in (9,11) else 'Harness' if i in (4,5,6) else 'Body',name,mat,obj)
    # Preserve CAD surface bodies for the connector, without making them collision solids.
    for i,shell in enumerate(stage.shells().vals()):
        if not shell.Closed():
            cap=rz(shell.translate((-b.x,-b.y,-z0)),162.55)
            put('Harness',f'PlugShell_{i}','Graphite' if i in (7,11) else 'Contact',cap)
    save('M3508_P19')

def m2006():
    sh=cq.importers.importStep(str(src/'M2006.stp')).shells().vals()
    assert len(sh)==35
    ctr=sh[17].BoundingBox().center
    z0=sh[4].BoundingBox().zmax
    for i in range(18):
        if i==7:
            continue  # second copy of the PCB
        s=cq.Solid.makeSolid(sh[i])
        obj=rz(s.translate((-ctr.x,-ctr.y,-z0)).rotate(O,(1,0,0),180),-135)
        if i==17:
            # Cut just above the top plate, isolating the D-shaft from the bearing seat.
            top=obj.BoundingBox().zmax
            boss=cyl(3.05,top-14.35,top+1)
            put('Output','D_Shaft','Steel',obj.intersect(boss))
            gear=obj.cut(boss)
            collar=cyl(5.08,top-15.11,top+1)
            put('Body','FrontBearing','Bearing',gear.intersect(collar))
            put('Body','Gearhead','Mark2006',gear.cut(collar))
            continue
        name,mat={0:('MotorCan','Anodized'),1:('EncoderBoard','PCB'),2:('Carrier','Anodized'),
                  3:('VentCap','Anodized'),4:('RotorSpindle','Bearing'),5:('RaceA','Steel'),
                  6:('RaceB','Bearing'),15:('SensorCable','Cable'),16:('StrainRelief','Graphite')
                  }.get(i,(f'Fastener_{i}','BlackOxide'))
        if 12<=i<=14:
            name,mat=f'Phase_{i-11}','Cable'
        put('Harness' if 12<=i<=15 else 'Body',name,mat,obj)
    for i in range(18,len(sh)):
        cap=rz(sh[i].translate((-ctr.x,-ctr.y,-z0)).rotate(O,(1,0,0),180),-135)
        put('Harness',f'PlugShell_{i}','Graphite' if i in (33,34) else 'Contact',cap)
    save('M2006_P36')

def winding():
    # Rounded bundles, 12 radial teeth. Procedural visible detail, not an electromagnetic model.
    vertices=[]; faces=[]
    for a in np.arange(12)*np.pi/6:
        rot=np.array([[np.cos(a),-np.sin(a),0],[np.sin(a),np.cos(a),0],[0,0,1]])
        for j in range(14):
            t=np.arange(40)*2*np.pi/40
            y=1.38*np.sign(np.cos(t))*np.abs(np.cos(t))**.64
            z=3.09*np.sign(np.sin(t))*np.abs(np.sin(t))**.64
            direction=np.stack([np.zeros_like(t),y,z],1)
            tangent=np.roll(direction,-1,axis=0)-np.roll(direction,1,axis=0)
            normal=np.cross(tangent,[1.,0.,0.])
            normal/=np.linalg.norm(normal,axis=1)[:,None]
            offset=len(vertices)
            for k in range(40):
                for l in range(8):
                    phi=l*np.pi/4
                    p=direction[k]+[6.05+j*.372,0,10.74]+.18*(normal[k]*np.cos(phi)+np.array([np.sin(phi),0,0]))
                    vertices.append(rot@p)
                    aa=offset+8*k+l; bb=offset+8*((k+1)%40)+l
                    cc=offset+8*((k+1)%40)+(l+1)%8; dd=offset+8*k+(l+1)%8
                    faces.extend([(aa,bb,cc),(aa,cc,dd)])
    v=np.array(vertices); f=np.array(faces)
    a,b,c=v[f].transpose(1,0,2)
    if np.sum(a*np.cross(b,c))<0:
        f=f[:,[0,2,1]]
    store('Body','EnamelledWindings','Copper',v,f)

def snail():
    raw=cq.importers.importStep(str(src/'Snail.stp')).solids().vals()
    items=[rz(x.rotate(O,(1,0,0),90),-135).translate((0,0,14.4)) for x in raw]
    main=items[0]
    tail=block(0,85,4.5,18,140,8)
    put('Harness','PhaseA','Cable',main.intersect(tail))
    for i,p in enumerate(items[1:]):
        put('Harness','Phase'+'BC'[i],'Cable',p)
    body=main.cut(tail)
    top=block(0,0,22.7,48,48,30)
    # The STEP has a smooth undetailed stator. Leave space for visible enamel windings.
    base=body.cut(top)
    bell=body.intersect(top)
    cavity=cyl(11.52,8.38,13.23).cut(cyl(5.34,8,14))
    bell=bell.cut(cavity)
    shaft=cyl(1.55,18.2,29)
    put('Output','RotorShaft','Steel',bell.intersect(shaft))
    put('Output','SlottedBell','MarkSnail',bell.cut(shaft))
    put('Body','Foot','Anodized',base)
    winding()
    for j,x in enumerate([-3,0,3]):
        grip=cq.Solid.makeCylinder(1.065,10,(x,36,4.5),(0,1,0))
        put('Harness',f'Sleeve{j}',('Blue','Ivory','Red')[j],grip)
    save('Snail_2305')

if __name__=='__main__':
    for task in sys.argv[3:] or ['gm','m3508','m2006','snail']:
        {'gm':gm,'m3508':m3508,'m2006':m2006,'snail':snail}[task]()
