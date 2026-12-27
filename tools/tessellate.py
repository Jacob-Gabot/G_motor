"""Export CAD triangles in mm. CadQuery 2.8. Run before build_usd.py."""
from pathlib import Path
import sys
import numpy as np
import cadquery as cq
from OCP.BRepMesh import BRepMesh_IncrementalMesh

import os
ROOT = Path(os.environ["G_MOTOR_CAD_ROOT"])
dest = Path(sys.argv[1])
dest.mkdir(parents=True, exist_ok=True)
parts = {}


def add(group, name, finish, obj):
    shape = obj.val() if isinstance(obj, cq.Workplane) else obj
    assert shape.isValid(), name
    BRepMesh_IncrementalMesh(shape.wrapped, .012, False, .165, True)
    points, faces = shape.tessellate(.5, .165)
    v = np.array([p.toTuple() for p in points])
    f = np.array(faces, dtype=np.int32)
    if shape.Volume() < 0:
        f = f[:, [0, 2, 1]]
    a, b, c = v[f].transpose(1, 0, 2)
    ok = np.linalg.norm(np.cross(b-a, c-a), axis=1) > 1e-10
    ids, idx = np.unique(f[ok].ravel(), return_inverse=True)
    key = f'{group}__{name}__{finish}'
    assert key + '_v' not in parts
    parts[key+'_v'] = v[ids]
    parts[key+'_f'] = idx.reshape(-1,3).astype(np.int32)


def go():
    file = next((ROOT/'8010').glob('GO*.stp'))
    solids = cq.importers.importStep(str(file)).solids().vals()
    assert len(solids) == 34 and solids[31].Volume() < 0
    b = solids[31].BoundingBox()
    origin = (92.5954, (b.ymin+b.ymax)/2, (b.zmin+b.zmax)/2)
    names = {11:('ElectronicsA','Graphite'),15:('ElectronicsB','Graphite'),
             18:('BusConnector','Graphite'),21:('RearCover','SatinAluminium'),
             22:('DriverBoard','PCB'),29:('Sleeve','Brass'),30:('BearingRing','Bearing'),
             31:('OutputFlange','Turned'),32:('Housing','SatinAluminium'),33:('InnerRace','Bearing')}
    for i, solid in enumerate(solids):
        if i in names:
            name,mat = names[i]
        elif 23 <= i <= 28:
            name,mat = f'SocketCap_{i-22:02}', 'BlackOxide'
        elif i in [13,20]:
            name,mat = f'Pin_{i}', 'Steel'
        elif i < 8:
            name,mat = f'CoverBolt_{i+1:02}', 'Steel'
        else:
            name,mat = f'Washer_{i}', 'Bearing'
        # Rotate CAD XYZ to YZX. The local output axis is now +Z.
        aligned = solid.translate(tuple(-n for n in origin)).rotate((0,0,0),(1,1,1),-120)
        add('Output' if 23 <= i <= 28 or i == 31 else 'Body',name,mat,aligned)
    np.savez(dest/'8010.npz', **parts)
    parts.clear()


def box(x,y,z,w,h,d,r=0):
    obj = cq.Workplane().box(w,h,d)
    if r:
        obj = obj.edges().fillet(r)
    return obj.translate((x,y,z))


def disc(x,y,z,r,d):
    return cq.Workplane().circle(r).extrude(d).translate((x,y,z))


def screw(r):
    head = disc(0,0,0,r,r*.54).edges('>Z').fillet(.36*r)
    for w,h in ((1.35,.27),(.27,1.35)):
        head = head.cut(box(0,0,.55*r,w*r,h*r,.68*r,.04*r))
    return head


def servo():
    source = ROOT/'s288/Ref_Unitree_S288_Servo.step'
    ref = cq.importers.importStep(str(source)).translate((0,0,13.5)).rotate((0,0,0),(0,0,1),90)
    dims = ref.val().BoundingBox()
    assert np.allclose((dims.xlen,dims.ylen,dims.zlen),(20,34,26),atol=.001)
    # Retain the STEP's outer profile and its four blind mounting holes.
    body = ref.intersect(box(0,-7.5,.425,24,40,19.15))
    body = body.edges('>Z').fillet(.105).edges('<Z').fillet(.09)
    # Socket shelf and sloping status window, estimated from the front photograph.
    body = body.cut(box(0,-9.05,9.1,23,8.6,4.6))
    ramp = (cq.Workplane('YZ',origin=(-5.25,0,0)).polyline([(-13.35,6.7),(-13.35,9.96),
             (-6.7,7.18),(-4.75,7.18),(-4.75,6.7)]).close().extrude(10.5))
    body = body.union(ramp).union(disc(0,0,6.5,7.19,3.5))
    window = box(0,0,0,5.1,2.1,.4,.12).rotate((0,0,0),(1,0,0),-22.69).translate((0,-10.25,8.61))
    body = body.cut(window)
    add('Body','LightPipe','Frosted',box(0,0,0,4.84,1.91,.17,.065).rotate((0,0,0),(1,0,0),-22.69).translate((0,-10.25,8.57)))
    for j,sg in enumerate([-1,1]):
        x=sg*7.69
        body=body.cut(box(sg*8,-9.05,6.1,5.34,8.6,7.3))
        shell=box(x,-9.05,6.17,4.48,7.94,7.26,.12)
        shell=shell.cut(box(x,-9.05,8.23,3.43,6.95,6.0,.14))
        shell=shell.cut(box(sg*5.59,-9.05,9.25,1,2.58,2.2))
        add('Body',f'BusSocket_{j}','Graphite',shell)
        for pin in range(3):
            tip=box(x,-9.05+(pin-1)*1.97,7.04,.47,.47,3.8,.066)
            add('Body',f'Contact_{j}_{pin}','Contact',tip)
    add('Body','Enclosure','Polymer',body)
    cover=ref.intersect(box(0,-7.5,-9.61,24,40,.78)).edges('<Z').fillet(.105)
    add('Body','PartingLine','Graphite',box(0,-7.5,-9.185,19.76,33.76,.09).edges('|Z').fillet(1.15))
    for x in (-8,8):
        for y in (7.5,-22.5):
            cover=cover.cut(disc(x,y,-10.2,.85,2))
    for i,(x,y) in enumerate([(-8.3,4.6),(8.3,4.6),(-8.3,-19.5),(5.1,-22.75)]):
        cover=cover.cut(disc(x,y,-10.2,1.79,1.6))
        add('Body',f'CaseScrew_{i}','BlackOxide',screw(1.49).rotate((0,0,0),(1,0,0),180).translate((x,y,-9.16)))
    add('Body','RearPlate','Polymer',cover)
    add('Body','RearInset','Graphite',box(0,-17.85,-10.018,10.94,3.4,.05).edges('|Z').fillet(.45))
    # The front and rear flanges share the same 10.5 mm pitch circle.
    for side,label in [(1,'Front'),(-1,'Rear')]:
        def put(name,mat,obj):
            if side < 0:
                obj = obj.rotate((0,0,0),(0,1,0),180)
            add('Output',label+name,mat,obj)
        put('Seal','Graphite',disc(0,0,10,6.82,.22))
        horn=disc(0,0,10.18,7,2.82).edges('|Z or >Z').fillet(.31)
        horn=horn.cut(disc(0,0,11.19,3.57,2.5))
        for a in np.arange(6)*np.pi/3+np.pi/2:
            horn=horn.cut(disc(5.25*np.cos(a),5.25*np.sin(a),10.01,.85,3.5))
        horn=horn.faces('>Z').edges().fillet(.092)
        put('Flange','Polymer',horn)
        put('Washer','Steel',disc(0,0,11.23,3.34,.48).cut(disc(0,0,11,2.28,1)).edges('>Z').fillet(.085))
        put('Fastener','Steel',screw(2.14).translate((0,0,11.67)))
    np.savez(dest/'s288.npz', **parts)


if __name__ == '__main__':
    go()
    servo()
