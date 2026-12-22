"""Tiles, recessed flat deck and connected structural trim from 425 roof evidence."""
import math
from metric_geometry import Face,MeshBuffer
from plan_173 import CAP,E,FLOORS,N,UPPER
from skin_173 import emit


def rect_points(w,s,e,n):
    return [(w,s),(e,s),(e,n),(w,n)]


def offset_ring(w,s,e,n,delta):
    return rect_points(w+delta,s+delta,e-delta,n-delta)


def vertex_ring(xy,z):
    return [(x,y,z) for x,y in xy]


def roof(b,key,rect,z,n,margin,depth):
    w,s,e,north=rect
    out=offset_ring(w,s,e,north,-margin)
    mid=offset_ring(w,s,e,north,depth*.60)
    inner=offset_ring(w,s,e,north,depth)
    q=MeshBuffer()
    tiles=MeshBuffer()
    fascia=MeshBuffer()
    rings=[vertex_ring(out,z-.31),vertex_ring(mid,z+.57),vertex_ring(inner,z+.975)]
    # Joining the planar surfaces with the two intermediate edge rails reproduces the shallow concavity.
    for v0,v1 in zip(rings,rings[1:]):
        for i in range(4):
            j=(i+1)%4
            q.add([v0[i],v0[j],v1[j],v1[i]],[(0,1,2,3)],"roof")
    for z0,z1 in ((z-.39,z-.30),(z-.49,z-.397),(z-.575,z-.507)):
        for i in range(4):
            j=(i+1)%4
            a,c=out[i],out[j]
            f=Face(a,c)
            f.band(fascia,0,f.length,z0,z1,-.021,.234,"stone")
    for i in range(4):
        j=(i+1)%4
        a,c=out[i],out[j]
        face=Face(a,c)
        rows=max(3,math.ceil(face.length/.228))
        for k in range(rows):
            t=(k+.5)/rows
            path=[]
            for ring,offset in zip(rings,(.075,.070,.064)):
                aa,bb=ring[i],ring[j]
                path.append(tuple(aa[r]+(bb[r]-aa[r])*t+(offset if r==2 else 0.) for r in range(3)))
            tiles.tube(path,.071,"tile" if k%6 else "ridge",8)
        for k in range(1,int(face.length/.64)):
            h=k*.64
            face.band(fascia,h-.035,h+.035,z-.586,z-.351,.035,.375,"lining")
        crease=[ring[i] for ring in rings]
        tiles.tube([(x,y,z+.101) for x,y,z in crease],.103,"ridge",12)
        edge=Face(inner[i],inner[j])
        edge.band(fascia,0,edge.length,z+.883,z+1.14,-.024,.176,"stone_light")
        edge.band(fascia,0,edge.length,z+1.105,z+1.174,-.042,.202,"stone")
    if key=="main":
        a,c,d,f=UPPER
        for x0,x1,y0,y1 in ((w+depth-.066,a,s+depth-.067,north-depth+.067),
                             (d,e-depth+.066,s+depth-.067,north-depth+.067),
                             (a,d,s+depth-.067,c), (a,d,f,north-depth+.067)):
            q.box(x0,x1,y0,y1,z+.765,z+.949,"roof")
    else:
        q.box(w+depth-.066,e-depth+.066,s+depth-.067,north-depth+.067,z+.765,z+.949,"roof")
    emit(b,"425-"+key+"-paired-tile-slopes-and-solid-flat-deck",q,"roof","S425-AIR","photo_estimated",n)
    emit(b,"425-"+key+"-editable-ribbed-and-hip-tiles",tiles,"roof_tile","S425-ANGLE","photo_estimated",n)
    emit(b,"425-"+key+"-continuous-cornice-with-under-eave-ends",fascia,"roof_detail","S425-ANGLE","photo_estimated",n)
    r=MeshBuffer()
    if key=="main":
        modules=((3.43,4.26,17.62,14.71,.121),(36.87,4.63,51.16,14.92,.122))
    else:
        modules=((w+1.21,s+5.45,e-1.27,s+6.92,.431),)
    for a,c,d,e,h in modules:
        r.box(a,d,c,e,z+.94,z+.94+h,"roof")
        for j in range(3):
            x=a+(d-a)*(.24+j*.26)
            y=e-.81
            r.circle(x,y,z+.94+h,z+1.27+h,.154,"lining",20)
            r.circle(x,y,z+1.23+h,z+1.29+h,.211,"metal",24)
    emit(b,"425-"+key+"-roof-service-bases",r,"roof_equipment","S425-AIR",n=n)


def build_roof(b):
    roof(b,"main",(0,0,E,N),FLOORS[6],5,.755,1.78)
    roof(b,"sixth",UPPER,CAP,6,.67,1.14)
