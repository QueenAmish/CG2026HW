"""Photo-located plumbing and condenser support for the outpatient clinic."""

import math

import build124 as b
from elevation32 import NW, PLATE, TERMINAL_N_D


def casing(cid,frame,u,z,w,projection,sources):
    d=-projection
    body=[(u-w/2,u+w/2,d-.447,d-.115,z,z+.54)]
    b.blocks(cid+"-case",body,"metal_ac","equipment","Roof",transform=frame,
             sources=sources,status="photo_estimated")
    fan_center=u-.12
    vv=[]
    for i in range(24):
        phase=math.tau*i/24
        for j in range(8):
            side=math.tau*j/8
            r=.184+.012*math.cos(side)
            vv.append(frame((fan_center+r*math.cos(phase),d-.467+.012*math.sin(side),
                             z+.273+r*math.sin(phase))))
    ff=[(i*8+j,i*8+(j+1)%8,(i+1)%24*8+(j+1)%8,(i+1)%24*8+j)
        for i in range(24) for j in range(8)]
    b.mesh(cid+"-fan-ring",vv,ff,"metal_dark","equipment","Roof",sources=sources,status="photo_estimated")
    vents=[]
    for j in range(1,10):
        h=(j-5)*.032
        r=math.sqrt(.181**2-h*h)
        vents.append((fan_center-r,fan_center+r,d-.470,d-.449,z+.273+h-.004,z+.273+h+.004))
    vents += [(u+.181,u+w/2-.031,d-.468,d-.444,z+.067+j*.046,z+.081+j*.046) for j in range(9)]
    b.blocks(cid+"-vent",vents,"metal_dark","equipment","Roof",transform=frame,
             sources=sources,status="photo_estimated")
    b.blocks(cid+"-base-seats",[(u+s-.053,u+s+.053,d-.414,d-.143,z-.045,z+.007) for s in (-.28,.28)],
             "metal_dark","equipment","Roof",transform=frame,sources=sources,status="photo_estimated")
    braces=[]
    for offset in (-.27,.27):
        x=u+offset
        b.blocks(cid+f"-bracket-{offset:+.2f}",[
            (x-.024,x+.024,d-.487,d+.025,z-.066,z-.017),
            (x-.040,x+.040,d-.033,d+.023,z-.329,z+.061)],
            "metal_dark","equipment","Roof",transform=frame,
            sources=sources,status="photo_estimated")
        braces.append(b.tube_data([frame((x,d-.018,z-.300)),frame((x,d-.430,z-.041))],.021,10))
    b.mesh(cid+"-angle-struts",*b.combine(braces),"metal_dark","equipment","Roof",
           sources=sources,status="photo_estimated")
    return d


def stack(cid,a,e,units,riser,project=0.,mat="pvc_aged",sources=PLATE):
    _,frame=b.edge_basis(a,e)
    d=-project
    for k,(u,z,w) in enumerate(units,1):
        casing(f"{cid}-unit-{k}",frame,u,z,w,project,sources)
        pts=[(u+w*.42,d-.156,z+.121),(u+w*.52,d-.092,z+.091),
             (u+w*.53,d-.080,z-.081),(riser-.039,d-.082,z-.206),(riser,d-.097,z-.272)]
        b.tube(f"{cid}-unit-{k}-branch",[frame(v) for v in pts],.018,"pvc_aged","drain","Roof",
               sources=sources,status="photo_estimated")
    gx,gy,_=frame((riser,d-.097,0))
    surface=b.ground_z(gx,gy)
    crest=max(z+.41 for _,z,_ in units) if units else b.TOP-.8
    v=[(riser-.63,d-.159,surface+.100),(riser-.12,d-.162,surface+.102),
       (riser,d-.099,surface+.156),(riser,d-.097,crest)]
    b.tube(cid+"-drain-riser",[frame(p) for p in v],.018,mat,"drain","Roof",
           sources=sources,status="photo_estimated")
    clips=[(riser-.034,riser+.034,d-.129,d+.013,h-.022,h+.022)
           for h in [surface+.61,surface+2.12,surface+3.65,surface+5.43,surface+6.67]
           if h+.12<crest]
    b.blocks(cid+"-wall-clips",clips,"metal_dark","drain","Roof",transform=frame,
             sources=sources,status="photo_estimated")


def rain(cid,a,e,u,project,top,mat="pvc_aged",sources=PLATE):
    _,frame=b.edge_basis(a,e)
    d=-project
    x,y,_=frame((u,d-.108,0))
    ground=b.ground_z(x,y)
    p=[(u+.268,d-.324,top+.048),(u+.241,d-.224,top-.074),
       (u+.092,d-.108,top-.249),(u,d-.099,top-.399),
       (u,d-.099,ground+.221),(u,d-.196,ground+.103),(u,d-.314,ground+.099)]
    b.tube(cid,[frame(q) for q in p],.044,mat,"drain","Roof",
           sources=sources,status="photo_estimated")
    brackets=[(u-.058,u+.056,d-.139,d+.011,h-.027,h+.027)
              for h in (ground+.59,21.35,23.17,25.56,27.37) if h<top-.30]
    b.blocks(cid+"-clamps",brackets,"metal_dark","drain","Roof",transform=frame,
             sources=sources,status="photo_estimated")


def brick_band(cid,a,e,limits,projection,sources):
    _,frame=b.edge_basis(a,e)
    u0,u1=limits
    parts=[]
    d=-projection
    for level in b.Z[1:]:
        z=level+.08
        pitch=(u1-u0)/math.ceil((u1-u0)/.117)
        for j in range(round((u1-u0)/pitch)):
            x=u0+pitch*j
            parts.append((x+.0027,x+pitch-.0027,d-.029,d+.006,z,z+.093))
    b.blocks(cid,parts,"brick_sill","trim","Roof",transform=frame,
             sources=sources,status="photo_estimated")


def fit_services():
    d=b.D
    stack("northwest-condenser", (6.53,d),(0,d),
          [(3.10,20.89,.84),(3.14,24.14,.87),(3.11,27.12,.88),(4.16,19.97,.82)],
          2.87,TERMINAL_N_D,sources=NW)
    stack("southeast-condenser", (0,0),(b.W,0),
          [(44.46,20.36,.83),(44.75,23.74,.86),(45.02,27.02,.83)],
          45.60,sources=PLATE)
    stack("south-middle-condenser", (0,0),(b.W,0),
          [(36.59,20.37,.83),(36.39,23.56,.87),(36.45,26.71,.83)],
          36.83,sources=PLATE)
    stack("east-terrace-condenser",(b.W,0),(b.W,b.N),
          [(7.29,27.27,.88),(10.78,23.53,.84),(10.67,27.32,.85)],
          11.34,sources=PLATE)
    stack("east-end-condenser",(b.W,0),(b.W,b.N),
          [(23.57,20.18,.86),(23.41,23.55,.86),(23.31,26.86,.88)],
          23.88,sources=PLATE)
    stack("west-corner-condenser",(0,b.D),(0,0),[(b.D-2.5,20.06,.84)],b.D-2.04,
          sources=PLATE)
    rain("northwest-cream-trunk",(6.53,d),(0,d),5.87,TERMINAL_N_D,b.TOP,sources=NW)
    rain("south-repair-pvc-trunk",(0,0),(b.W,0),47.16,0.,b.TOP+.2)
    rain("south-mid-aged-trunk",(0,0),(b.W,0),31.03,0.,b.TOP,mat="copper_aged")
    rain("east-terrace-aged-trunk",(b.W,0),(b.W,b.N),12.04,0.,b.TOP,mat="copper_aged")
    rain("east-end-aged-trunk",(b.W,0),(b.W,b.N),26.77,0.,b.TOP)
    rain("west-wall-aged-trunk",(0,b.D),(0,0),b.D-4.46,0.,b.TOP,mat="copper_aged")
    brick_band("east-return-horizontal-courses",(b.W,0),(b.W,b.N),(6.45,b.N-.10),0.,PLATE)
    brick_band("west-return-horizontal-courses",(0,b.D),(0,0),(.07,b.D-.09),0.,PLATE)
