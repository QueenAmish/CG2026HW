"""Photo-constrained 425 masonry, clear openings, timber ornaments and layered roof."""
import math
from pathlib import Path
import bpy
from metric_geometry import Face,MeshBuffer,Port
from plan_173 import CAP,E,EAST,FLOORS,MAIN,N,UPPER,level

NORTH_PIERS=((1.02,.52),(8.62,.49),(16.43,.53),(20.26,.51),(31.41,.51),(35.19,.49),(43.16,.50),(50.89,.47),(54.30,.52))


def emit(b,key,mesh,role,source="S425-FIT",state="inferred",n=0,walk=None,room=None):
    if mesh.faces:
        return b.emit(key,key,mesh,role,(source,),state,level(n) if n else "",walk,room)


def span_shell(rect):
    w,s,e,n=rect
    return {"south":Face((w,s),(e,s)),"east":Face((e,s),(e,n)),
            "north":Face((e,n),(w,n)),"west":Face((w,n),(w,s))}


def trim_window(f,q,p,guard=False,short=False):
    lo,hi=p.bottom+.043,p.head-.043
    a,c=p.left+.047,p.right-.044
    divisions=(3 if c-a>1.65 else 2) if not short else 1
    pos=[a+(c-a)*i/divisions for i in range(divisions+1)]
    z=(lo,hi) if short else (lo,lo+(hi-lo)*.73,hi)
    for u in pos: f.band(q,u-.027,u+.027,lo,hi,.146,.237,"frame")
    for u,v in zip(pos,pos[1:]):
        for hh in z:
            f.band(q,u,v,hh-.029,hh+.029,.150,.243,"frame")
        for h1,h2 in zip(z,z[1:]):
            f.band(q,u+.027,v-.028,h1+.029,h2-.028,.194,.215,"glass")
    f.band(q,a-.106,c+.105,lo-.097,lo-.018,-.138,.166,"stone_light")
    f.band(q,a-.077,c+.076,hi+.041,hi+.092,-.076,.115,"lining")
    if guard:
        for u in (a,c):
            f.band(q,u-.018,u+.021,lo+.01,hi-.01,-.017,.015,"metal")
        for h in (lo+.13,lo+.63,hi-.11):
            f.band(q,a,c,h-.014,h+.014,-.037,-.016,"metal")
        for i in range(1,math.ceil((c-a)/.162)):
            u=a+(c-a)*i/math.ceil((c-a)/.162)
            f.band(q,u-.008,u+.008,lo+.061,hi-.022,-.025,-.009,"metal")


def photo_openings(side,f,n,elev):
    z=FLOORS[n]
    if n==6:
        if side in {"north","south"}: stations=(1.83,4.96,8.06,11.15)
        else: stations=(2.82,8.42,12.33)
        return [Port(x-.69,x+.69,z+.695,z+2.415) for x in stations if x+1.0<f.length]
    if side=="north":
        positions=(2.9,6.7,10.56,14.48,18.39,22.13,25.71,29.51,33.31,37.09,41.13,45.2,49.22,52.40)
        out=[]
        for i,wx in enumerate(positions):
            if n==1 and abs(wx-MAIN)<3.6: continue
            d=f.length-wx
            width=2.71 if n>1 and i not in (0,13) else 2.35
            out.append(Port(d-width*.5,d+width*.5,z+.733,z+2.598))
        if n==1:
            d=f.length-MAIN
            out.append(Port(d-3.00,d+3.00,z-.023,z+2.775))
        return sorted(out,key=lambda p:p.left)
    if side=="south":
        rows=(3.67,8.05,12.24,17.18,21.6,26.1,30.76,35.43,39.45,44.21,48.69,52.01)
        return [Port(x-(1.14 if i not in (0,11) else .89),x+(1.14 if i not in (0,11) else .89),
                     z+(.812 if i%3 else .933),z+2.545) for i,x in enumerate(rows)]
    if side=="east":
        stations=(3.37,8.11,13.04,16.02) if n==1 else (5.14,8.43,13.86)
        pts=[Port(x-.37,x+.37,z+.88,z+2.586) for x in stations if not (n==1 and abs(x-EAST)<2.44)]
        if n==1: pts.append(Port(EAST-1.14,EAST+1.14,z-.018,z+2.51))
        return pts
    return [Port(x-.48,x+.48,z+.958,z+2.43) for x in (2.72,6.52,12.87)]


def exterior(b):
    for n,z in FLOORS.items():
        upper=FLOORS.get(n+1,CAP)
        rect=UPPER if n==6 else (0,0,E,N)
        for side,f in span_shell(rect).items():
            ports=photo_openings(side,f,n,z)
            q=f.wall(z-.017,upper-.012,.281,ports,masonry=n<=5)
            emit(b,f"425-{level(n)}-{side}-wall-with-actual-cutouts",q,"wall","S425-FENCE",n=n,walk="obstacle")
            framed=MeshBuffer()
            for port in ports:
                if port.bottom>=z:
                    trim_window(f,framed,port,n==1,port.right-port.left<1.06)
            emit(b,f"425-{level(n)}-{side}-inset-fixed-and-opening-sashes",framed,"window",
                 "S425-FRONT" if side=="north" else "S425-AIR",n=n,walk="obstacle")
    strips=MeshBuffer()
    front=span_shell((0,0,E,N))["north"]
    h0=FLOORS[1]+.107
    spring=FLOORS[6]-.582
    h1=spring+.044
    breaks=[]
    for x,w in NORTH_PIERS:
        u=E-x
        breaks.append((u-w*.55,u+w*.55))
        # Square-backed brick pier with a narrow geometric return across the full height.
        front.band(strips,u-w*.55,u+w*.55,h0,h1,-.192,.012,"mortar")
        front.band(strips,u-w*.5,u+w*.5,h0-.012,h1+.004,-.248,-.175,"brick")
        front.band(strips,u-w*.5-.007,u-w*.5+.032,h0-.012,h1+.004,-.25,-.185,"alt")
    # This strip connects all of the pillars and replaces the separate pilaster hats.
    front.band(strips,.014,E-.014,spring,spring+.058,-.747,.061,"stone_light")
    for n in (1,2,3,4,5):
        z=FLOORS[n]
        cuts=breaks[:]
        if n==1: cuts.append((E-MAIN-3.10,E-MAIN+3.10))
        endpoints=[.014,*(i for pair in sorted(cuts) for i in pair),E-.014]
        for a,c in zip(endpoints[::2],endpoints[1::2]):
            if c-a>.008: front.band(strips,a,c,z+.12,z+.192,-.101,.005,"stone")
    emit(b,"425-connected-north-brick-pilasters-and-elevation-bands",strips,"detail","S425-ANGLE","photo_estimated")
    north_entry(b)
    secondary(b)
    wide_balcony(b)
    condensers=MeshBuffer()
    for n,sites in {2:(6.86,11.63,35.4,43.14),3:(4.27,18.47,40.89,48.63),4:(17.8,31.37,39.4,53.06),5:(36.9,44.29)}.items():
        z=FLOORS[n]
        for x in sites:
            u=E-x
            front.band(condensers,u-.33,u+.33,z+.231,z+.71,-.39,-.042,"equipment")
            front.band(condensers,u-.302,u+.302,z+.277,z+.472,-.413,-.387,"stone_dark")
            for j in range(7):
                t=z+.29+j*.027
                front.band(condensers,u-.276,u+.268,t,t+.009,-.417,-.40,"lining")
            for j in (-.255,.255):
                front.band(condensers,u+j-.018,u+j+.018,z+.174,z+.232,-.42,.022,"iron")
                condensers.tube([front.p(u+j,z+.174,-.377),front.p(u+j,z-.071,.009)],.017,"iron",8)
    emit(b,"425 separately attached outdoor cases and brackets",condensers,"equipment","S425-ANGLE","photo_estimated")


def draw_sign(b,face,x,z):
    q=MeshBuffer()
    font_path=Path("C:/Windows/Fonts/msyh.ttc")
    if not font_path.exists(): raise RuntimeError("Microsoft YaHei is needed for the 425 carved nameplate")
    font=bpy.data.fonts.load(str(font_path),check_existing=True)
    for i,char in enumerate("曾憲梓堂南院"):
        curve=bpy.data.curves.new(f"425-nameplate-{i}","FONT")
        curve.body=char
        curve.font=font
        curve.size=.49
        curve.extrude=.016
        curve.align_x="CENTER"
        curve.align_y="CENTER"
        ob=bpy.data.objects.new(f"425-glyph-{i}",curve)
        b.scene.collection.objects.link(ob)
        dg=bpy.context.evaluated_depsgraph_get()
        handle=ob.evaluated_get(dg)
        mesh=handle.to_mesh()
        shift=x+(i-2.5)*.817
        coordinates=[face.p(shift+v.co.x,z+v.co.y,-2.607-v.co.z) for v in mesh.vertices]
        q.add(coordinates,[tuple(p.vertices) for p in mesh.polygons],"ivory")
        handle.to_mesh_clear()
        bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.curves.remove(curve)
    emit(b,"425-hall-name-six-geometry-characters",q,"sign","S425-FRONT","photo_estimated",1)


def canopy(q,x0,x1,y0,y1,z,northward=True):
    if northward:
        q.box(x0,x1,y0,y1,z-.168,z+.05,"stone_light")
        q.add([(x0,y0,z+.48),(x1,y0,z+.48),(x1,y1,z+.099),(x0,y1,z+.099),
               (x0,y0,z+.395),(x1,y0,z+.395),(x1,y1,z+.047),(x0,y1,z+.047)],
              [(0,1,2,3),(1,5,6,2),(0,3,7,4),(3,2,6,7),(0,4,5,1),(4,7,6,5)],"roof")

        for i in range(46):
            x=x0+.097+i*(x1-x0-.19)/45
            q.tube([(x,y0,z+.52),(x,y0+(y1-y0)*.74,z+.23),(x,y1,z+.134)],.063,"tile",9)
        q.tube([(x0,y1,z+.099),(x1,y1,z+.099)],.074,"ridge",12)
        q.tube([(x0,y0,z+.518),(x1,y0,z+.518)],.060,"tile",9)
    else:
        q.box(x0,x1,y0,y1,z-.151,z+.037,"stone_light")
        q.add([(x0,y0,z+.43),(x1,y0,z+.068),(x1,y1,z+.068),(x0,y1,z+.43),
               (x0,y0,z+.352),(x1,y0,z+.022),(x1,y1,z+.022),(x0,y1,z+.352)],
              [(0,1,2,3),(1,5,6,2),(0,3,7,4),(3,2,6,7),(0,4,5,1),(4,7,6,5)],"roof")

        for i in range(27):
            y=y0+.089+i*(y1-y0-.175)/26
            q.tube([(x0,y,z+.46),((x0+x1)*.5,y,z+.29),(x1,y,z+.103)],.058,"tile",8)
        q.tube([(x1,y0,z+.087),(x1,y1,z+.087)],.068,"ridge",10)


def north_entry(b):
    z=FLOORS[1]
    f=span_shell((0,0,E,N))["north"]
    q=MeshBuffer()
    canopy(q,MAIN-6.32,MAIN+6.32,N-.12,N+2.73,z+3.196)
    c=E-MAIN
    f.band(q,c-2.81,c+2.81,z+2.662,z+3.179,-2.593,-2.371,"stone_dark")
    f.band(q,c-2.886,c+2.878,z+2.621,z+2.70,-2.606,-2.38,"stone_light")
    f.band(q,c-2.885,c+2.884,z+3.143,z+3.203,-2.607,-2.361,"stone_light")
    for x in (MAIN-3.32,MAIN+3.32):
        y=N+2.201
        q.lathe(x,y,[(z-.007,.309),(z+.038,.311),(z+.071,.308),(z+3.10,.308),
                    (z+3.15,.309),(z+3.17,.309)],"stone",64)
        for j in range(36):
            t=math.tau*j/36
            xx=x+math.cos(t)*.308
            yy=y+math.sin(t)*.308
            q.tube([(xx,yy,z+.034),(xx,yy,z+3.153)],.0048,"lining",6)
    for x in (MAIN-4.70,MAIN+4.71):
        q.circle(x,N+1.63,z+3.01,z+3.037,.124,"light",24)
    emit(b,"425-north-entry-deep-circular-posts-and-green-profile-canopy",q,"column","S425-FRONT","photo_estimated",1,"obstacle")
    draw_sign(b,f,c,z+2.901)
    q=MeshBuffer()
    y=N-.313
    for x in (MAIN-2.982,MAIN+2.981):
        q.box(x-.067,x+.068,y-.43,N+.012,z,z+2.806,"stone_light")
    q.box(MAIN-3.068,MAIN+3.061,y-.414,N+.013,z+2.764,z+2.854,"stone_light")
    emit(b,"425-thick-open-portal-returns-and-lintel",q,"door","S425-FRONT","photo_estimated",1,"obstacle")


def secondary(b):
    z=FLOORS[1]
    q=MeshBuffer()
    canopy(q,E-.013,E+2.13,EAST-2.69,EAST+2.69,z+2.86,False)
    for y in (EAST-2.39,EAST+2.39):
        q.box(E+1.62,E+1.92,y-.107,y+.11,z,z+2.76,"brick")
        q.box(E+1.55,E+1.971,y-.166,y+.165,z,z+.145,"stone")
        q.box(E+1.47,E+2.023,y-.215,y+.213,z+2.702,z+2.786,"stone_light")
    emit(b,"425-east-flat-tread-access-vaulted-tile-canopy",q,"canopy","S425-ANGLE","photo_estimated",1,"obstacle")
    q=MeshBuffer()
    f=span_shell((0,0,E,N))["east"]
    for y in (EAST-1.08,EAST+1.08):
        f.band(q,y-.064,y+.062,z,z+2.528,-.04,.33,"panelling")
        q.box(E-.96,E-.09,y-.035,y+.035,z+.043,z+2.45,"glass_mid")
    f.band(q,EAST-1.135,EAST+1.135,z+2.439,z+2.51,-.049,.286,"panelling")
    emit(b,"425-east-inset-framed-double-leaves",q,"door","S425-AIR",n=1,walk="obstacle")


def wide_balcony(b):
    q=MeshBuffer()
    z=FLOORS[5]
    a,c=20.13,32.55
    q.box(a,c,N-.092,N+1.165,z-.209,z+.025,"stone_light")
    q.box(a-.014,c+.038,N+1.131,N+1.199,z-.258,z-.147,"lining")
    for i in range(6):
        x=a+(c-a)*i/6
        q.box(x-.013,x+.06,N+.996,N+1.159,z+.025,z+.819,"stone_light")
        q.box(x+.134,x+(c-a)/6-.10,N+1.02,N+1.073,z+.119,z+.483,"brick")
        q.box(x+.08,x+(c-a)/6-.044,N+.978,N+1.174,z+.478,z+.542,"stone_light")
        for j in range(1,6):
            v=x+(c-a)*j/36
            q.box(v-.014,v+.014,N+1.048,N+1.076,z+.539,z+.795,"metal")
    q.box(a,c,N+.983,N+1.158,z+.799,z+.88,"stone_light")
    emit(b,"425-north-fifth-level-brick-panel-terrace-and-cap",q,"balcony","S425-ANGLE","photo_estimated",5)
