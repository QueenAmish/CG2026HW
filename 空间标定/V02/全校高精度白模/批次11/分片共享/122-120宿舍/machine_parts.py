"""Editable traction-machine details for the two inferred roof service rooms."""

import math

from white_mesh import Geometry


def wheel_ring(mesh, x0, x1, y, center_z, inner, outer, count=36):
    vertices = [(x,y+r*math.cos(math.tau*i/count),center_z+r*math.sin(math.tau*i/count))
                for x in (x0,x1) for r in (inner,outer) for i in range(count)]
    polygons = []
    for i in range(count):
        j = (i+1)%count
        polygons.extend([(i,j,count+j,count+i), (2*count+i,3*count+i,3*count+j,2*count+j),
                         (count+i,count+j,3*count+j,3*count+i), (i,2*count+i,2*count+j,j)])
    mesh.push(vertices,polygons)


def traction_machine(x, y, z):
    motor, sheave = Geometry(), Geometry()
    motor.chamfer_box(x-1.09,x+1.09,y-.44,y+.48,z,z+.125,.046)
    for u in (x-.778,x+.383):
        motor.chamfer_box(u-.27,u+.275,y-.299,y+.308,z+.119,z+.215,.025)
        for v in (y-.222,y+.229):
            motor.tube((u+.184,v,z+.211),(u+.184,v,z+.241),.023,10)
    motor.chamfer_box(x-1.019,x-.270,y-.255,y+.254,z+.204,z+.283,.027)
    motor.chamfer_box(x-.286,x+.101,y-.226,y+.226,z+.118,z+.224,.024)
    motor.chamfer_box(x+.740,x+.984,y-.226,y+.225,z+.119,z+.222,.022)
    motor.chamfer_box(x-.949,x-.79,y-.125,y+.125,z+.277,z+.403,.023)
    motor.chamfer_box(x-.457,x-.30,y-.125,y+.125,z+.277,z+.403,.023)
    axis = z+.564
    motor.tube((x-.999,y,axis),(x-.308,y,axis),.212,36)
    motor.tube((x-1.055,y,axis),(x-.983,y,axis),.179,32,.211)
    for i in range(21):
        angle = math.tau*i/21
        v,w = y+.208*math.cos(angle),axis+.208*math.sin(angle)
        motor.tube((x-.965,v,w),(x-.338,v,w),.016,10)
    motor.chamfer_box(x-.786,x-.488,y-.116,y+.124,axis+.19,axis+.287,.029)
    motor.chamfer_box(x-.274,x+.084,y-.197,y+.198,z+.215,z+.722,.040)
    motor.tube((x-.306,y,axis),(x-.245,y,axis),.127,24)
    motor.tube((x+.075,y,axis),(x+.824,y,axis),.059,23)
    motor.tube((x+.091,y,axis),(x+.218,y,axis),.126,25)
    motor.tube((x+.221,y,axis),(x+.285,y,axis),.112,23)
    for i in range(6):
        angle = math.tau*i/6
        v,w = y+.085*math.cos(angle),axis+.085*math.sin(angle)
        motor.tube((x+.143,v,w),(x+.235,v,w),.015,10)
    motor.chamfer_box(x+.771,x+.963,y-.263,y+.264,z+.215,z+.485,.023)
    motor.tube((x+.767,y,axis),(x+.967,y,axis),.123,27)

    sheave.tube((x+.288,y,axis),(x+.715,y,axis),.131,32)
    for plate in (x+.326,x+.682):
        wheel_ring(sheave,plate,plate+.043,y,axis,.102,.257)
    grooves = [x+.391+i*.072 for i in range(4)]
    for u in [x+.343,*[p+.032 for p in grooves]]:
        wheel_ring(sheave,u,u+.021,y,axis,.218,.282)
    wheel_ring(sheave,x+.367,x+.682,y,axis,.141,.256)
    for u in grooves:
        radius = .270
        path = [(u,y+radius,axis-.43)]
        path.extend((u,y+radius*math.cos(math.pi*i/18),axis+radius*math.sin(math.pi*i/18)) for i in range(19))
        path.append((u,y-radius,axis-.43))
        for a,b in zip(path,path[1:]):
            sheave.tube(a,b,.009,10)
    for v in (y-.27,y+.27):
        sheave.chamfer_box(x+.347,x+.702,v-.019,v+.019,z+.122,z+.144,.008)
    return motor,sheave


def controls(right, north, z):
    cabinet = Geometry()
    x = right-.781
    near,far = north-2.997,north-2.31
    cabinet.chamfer_box(x-.015,right-.251,near-.021,far+.021,z,z+.106,.025)
    cabinet.chamfer_box(x,right-.259,near,far,z+.095,z+1.746,.028)
    cabinet.chamfer_box(x-.027,x+.008,near+.025,far-.025,z+.153,z+1.699,.016)
    cabinet.chamfer_box(x-.044,x-.024,near+.174,far-.145,z+1.128,z+1.504,.024)
    cabinet.chamfer_box(x-.056,x-.043,near+.215,far-.186,z+1.335,z+1.467,.009)
    for v in (near+.247,near+.336,near+.423):
        cabinet.tube((x-.061,v,z+1.235),(x-.043,v,z+1.235),.020,14)
    for u in range(10):
        h = z+.287+.039*u
        cabinet.box(x-.046,x-.025,near+.120,far-.129,h,h+.013)
    v = far-.097
    for h in (.885,1.109):
        cabinet.tube((x-.025,v,z+h),(x-.087,v,z+h),.016,12)
    cabinet.tube((x-.089,v,z+.885),(x-.089,v,z+1.109),.016,12)
    for h in (.237,1.583):
        cabinet.tube((x-.012,near+.021,z+h),(x-.012,near+.021,z+h+.079),.017,12)
    return cabinet


def raceway(center, right, n, z):
    g = Geometry()
    v = n-.266
    g.chamfer_box(center-.854,right-.183,v-.064,v+.051,z+.115,z+.169,.012)
    g.chamfer_box(right-.211,right-.148,n-2.544,v+.058,z+.116,z+.167,.015)
    for u in (center-.674,center+.384,right-.336):
        g.chamfer_box(u-.034,u+.034,v-.086,n-.169,z+.090,z+.136,.010)
    for offset in (-.089,.021,.087):
        x = center-.66+offset
        p = [(x,n-1.05,z+.842),(x,n-.701,z+.852),(x,n-.516,z+.695),
             (x,n-.436,z+.316),(x,v-.040,z+.149)]
        for a,b in zip(p,p[1:]):
            g.tube(a,b,.013,12)
    for offset in (-.072,.051):
        x = right-.289+offset
        path = [(x,n-2.391,z+.287),(x,n-2.217,z+.174),(right-.181,n-2.139,z+.150)]
        for a,b in zip(path,path[1:]):
            g.tube(a,b,.015,12)
    return g
