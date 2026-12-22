"""665 primary walls, arched balconies, historic entrance, and the tiled roof."""
import math
from pathlib import Path
import bpy

from geometry665 import Mesh,Opening,Wall
from model665 import (
    FIRST,FLOORS,HEIGHTS,ROOF_Z,RING,COURT,CORE,WEST,EAST,MAIN_SOUTH,SOUTH,ELBOW,NW_X,NW_Y,
    WALL,ENTRY,P_ENT,P_HIST,P_ROOF,P_FROZEN,P_SUPPORT,
)
from rooms665 import door


def slab(builder,level,z,cut):
    bands=sorted({SOUTH,MAIN_SOUTH,ELBOW,NW_Y,0,COURT[2],COURT[3],CORE[2],CORE[3]})
    mesh=Mesh()
    for a,b in zip(bands,bands[1:]):
        y=(a+b)*.5
        if y<MAIN_SOUTH:
            span=(WEST,1.06)
        elif y<ELBOW:
            span=(WEST,EAST)
        elif y<NW_Y:
            span=(NW_X,EAST)
        else:
            span=(NW_X,EAST)
        allowed=[span]
        for x0,x1,y0,y1 in (COURT,CORE) if cut else ():
            if y0<y<y1:
                allowed=[cut for lo,hi in allowed for cut in ((lo,min(hi,x0)),(max(lo,x1),hi))
                         if cut[1]-cut[0]>.0001]
        for lo,hi in allowed:
            left_a=NW_X*a/NW_Y if y>=NW_Y and lo==NW_X else lo
            left_b=NW_X*b/NW_Y if y>=NW_Y and lo==NW_X else lo
            mesh.prism([(left_a,a),(hi,a),(hi,b),(left_b,b)],z-.217,z,"floor")
    builder.add(level+"-concrete-slab",mesh,"floor",level,P_FROZEN,"inferred","both")


def get_wall(i):
    a,b=RING[i],RING[(i+1)%len(RING)]
    previous=RING[i-1]
    next_=RING[(i+2)%len(RING)]
    def half(a,b,c):
        d,e=(b[0]-a[0],b[1]-a[1]),(c[0]-b[0],c[1]-b[1])
        scale=math.hypot(*d)*math.hypot(*e)
        return (d[0]*e[1]-d[1]*e[0])/(scale+d[0]*e[0]+d[1]*e[1])
    return Wall(a,b,(half(previous,a,b),half(a,b,next_)))


def glazing(builder,key,face,port,level,source,state,barred):
    a,b,lo,hi=port.start,port.end,port.bottom,port.top
    jamb=Mesh()
    mid=lo+(hi-lo)*.70
    for i in (a,a+(b-a)*.50-.022,b-.049):
        face.box(jamb,i,i+.049,lo,hi,.078,.154,"frame")
    for z in (lo,mid,hi-.041):
        face.box(jamb,a+.041,b-.045,z,z+.041,.083,.151,"frame")
    face.box(jamb,a-.073,b+.073,lo-.095,lo-.010,-.113,.251,"stone_light")
    face.box(jamb,a-.056,b+.056,hi+.012,hi+.071,-.054,.027,"cover")
    builder.add(key+"-frame-sill-and-header",jamb,"window_frame",level,source,state,"obstacle")
    glass=Mesh()
    face.box(glass,a+.049,b-.049,lo+.040,hi-.039,.104,.118,"glass")
    builder.add(key+"-pane",glass,"window",level,source,state,"obstacle")
    if barred:
        grille=Mesh()
        for i in range(1,7):
            s=a+(b-a)*i/7
            face.pipe(grille,[(s,lo+.059),(s,hi-.056)],-.014,.012,"steel",8)
        for z in (lo+.23,mid-.14,hi-.24):
            face.pipe(grille,[(a+.031,z),(b-.032,z)],-.014,.011,"steel",8)
        builder.add(key+"-vertical-protective-bars",grille,"window_grille",level,source,state,"obstacle")


def facade_openings(i,z,index,face):
    patterns=(
        ((2.32,5.78),1.77),((2.42,6.68,10.49),1.58),((2.00,5.50,9.34,12.53,15.80),1.51),
        ((3.14,7.35,10.95,13.00),1.67),((2.24,6.0,9.79,13.58,17.28),1.75),
        ((2.0,4.77),1.31),((2.60,4.58),1.12),((1.10,),.72),
        ((2.15,5.99,10.0,13.70),1.73),
    )
    centers,width=patterns[i]
    opens=[]
    if i==2 and index==0:
        s=ENTRY[0]-RING[2][0]
        opens.append(Opening(s-1.05,s+1.05,z,z+2.312,True))
    if i==2 and index>0:
        for x in (9.32,15.47):
            s=x-RING[2][0]
            opens.append(Opening(s-.589,s+.589,z,z+2.279,True))
    if i==1 and index>0:
        opens.append(Opening(6.28-.58,6.28+.58,z,z+2.279,True))
    for c in centers:
        a,b=c-width/2,c+width/2
        if any(port.start-.09 < b and port.end+.09 > a for port in opens):
            continue
        bottom=.83 if index or i not in (4,2) else .706
        if i==6:
            bottom=1.08
        opens.append(Opening(a,b,z+bottom,z+2.46))
    return sorted(opens,key=lambda port:port.start)


def facades(builder,i):
    z=FLOORS[i]
    step=HEIGHTS[i]
    level=f"L{i+1}"
    names=("short-south","inner-west-wing","south-main","east-gable",
           "north-wall","chamfer-northwest","west-stair","west-jog","long-west-wing")
    for j,name in enumerate(names):
        face=get_wall(j)
        key=level+"-"+name
        ports=facade_openings(j,z,i,face)
        body=face.body(z,z+step,WALL,ports)
        builder.add(key,body,"wall",level,P_SUPPORT,"inferred","obstacle")
        for index,port in enumerate(ports,1):
            part=key+f"-opening-{index:02d}"
            if port.door:
                src=(P_ENT,P_HIST) if i==0 else P_HIST
                door(builder,part,face,port,level,WALL,src,"photo_estimated",sliding=(j==1))
            else:
                glazing(builder,part,face,port,level,P_SUPPORT,"inferred",i==0 or j in (1,6))
        sash=Mesh()
        face.box(sash,0,face.length,z+step-.194,z+step-.095,-.045,.012,"cover",True)
        if not i:
            spans=[(0,face.length)]
            for door_ in [o for o in ports if o.door]:
                spans=[p for a,b in spans for p in ((a,min(b,door_.start)),(max(a,door_.end),b)) if p[1]>p[0]]
            for a,b in spans:
                face.box(sash,a,b,z-.192,z+.232,-.036,.021,"plinth",True)
        if i and j==2:
            for x in (2.43,6.32,9.49,13.69,17.33):
                s=x-RING[2][0]
                if s>.30 and s<face.length-.30 and all(not (o.start-.10<s<o.end+.10) for o in ports):
                    face.box(sash,s-.085,s+.085,z+.17,z+step-.208,-.065,.008,"wall")
        builder.add(key+"-continuous-elevation-belt-and-trim",sash,"facade_trim",level,
                    P_HIST if j in (1,2) else P_SUPPORT,"photo_estimated" if j in (1,2) else "inferred")
    if i>0:
        balconies(builder,i)


def balcony(builder,key,cx,cy,z,level,turn):
    radius=.904 if turn==0 else .779
    projection=.76 if turn==0 else .64
    def bow(theta,r,p):
        if turn==0:
            return cx+r*math.cos(theta),cy-p*math.sin(theta)
        return cx+p*math.sin(theta),cy+r*math.cos(theta)
    outside=[bow(math.pi*k/24,radius,projection) for k in range(25)]
    shell=Mesh()
    shell.prism(outside,z-.233,z,"floor")
    inside=[(cx+(a-cx)*.854,cy+(b-cy)*.854) for a,b in outside]
    n=len(outside)
    curved=[(a,b,z+height) for height in (-.014,.946) for loop in (outside,inside) for a,b in loop]
    wallfaces=[(i,i+1,2*n+i+1,2*n+i) for i in range(n-1)]
    wallfaces.extend((n+i,3*n+i,3*n+i+1,n+i+1) for i in range(n-1))
    shell.add(curved,[tuple(reversed(f)) for f in wallfaces],"wall",True)
    topfaces=[(2*n+i,2*n+i+1,3*n+i+1,3*n+i) for i in range(n-1)]
    topfaces.extend((i,n+i,n+i+1,i+1) for i in range(n-1))
    topfaces.extend(((0,2*n,3*n,n),(n-1,2*n-1,4*n-1,3*n-1)))
    shell.add(curved,[tuple(reversed(f)) for f in topfaces],"cover")
    builder.add(key+"-curved-slab-and-solid-balustrade",shell,"balcony",level,P_HIST,"photo_estimated","both")
    coping=Mesh()
    coping.tube([(*xy,z+.950) for xy in outside],.040,"stone_light",10)
    coping.tube([(*xy,z-.147) for xy in outside],.022,"cover",10)
    builder.add(key+"-two-continuous-curved-bands",coping,"facade_trim",level,P_HIST,"photo_estimated")


def balconies(builder,i):
    level=f"L{i+1}"
    z=FLOORS[i]
    for j,x in enumerate((9.32,15.47),1):
        balcony(builder,f"{level}-court-side-arc-bay-{j}",x,MAIN_SOUTH,z,level,0)
        builder.path(f"{level}-arc-bay-{j}-threshold",level,[(x,-11.56,z),(x,MAIN_SOUTH-.35,z)],.168)
    y=SOUTH+6.28
    balcony(builder,level+"-west-wing-arc-bay",1.06,y,z,level,1)
    builder.path(level+"-wing-arc-door",level,[(.40,y,z),(1.37,y,z)],.16)


def gate_leaf(mesh,at,depth,z,width,parked=0):
    x0=depth
    y0=at
    def place(u,v,h):
        return x0-u*math.sin(parked)+v*math.cos(parked),y0+u*math.cos(parked)+v*math.sin(parked),h
    for a,b in ((0,.046),(width-.046,width)):
        mesh.box(a,b,0,.064,z+.029,z+2.29,"steel",place,True)
    for h in (z+.027,z+2.251):
        mesh.box(.045,width-.045,0,.064,h,h+.050,"steel",place,True)
    mesh.box(.045,width-.045,.008,.056,z+.81,z+1.29,"steel",place,True)
    for area in ((z+.078,z+.792),(z+1.306,z+2.234)):
        low,high=area
        for k in range(7):
            s=.103+k*.066
            cap=high-.060-k*.065
            mesh.box(s,s+.018,.006,.054,low,cap,"steel",place,True)
            mesh.box(s,width-.093,.006,.054,cap,cap+.017,"steel",place,True)
        for k in range(5):
            y=width-.091-k*.065
            mesh.box(y-.016,y,.007,.055,low+.025,high-.087-k*.065,"steel",place,True)
    mesh.box(width-.135,width-.087,-.025,.081,z+.966,z+1.158,"frame",place,True)


def inscription(builder,lettering):
    fontpath=Path("C:/Windows/Fonts/simkai.ttf")
    facefont=bpy.data.fonts.load(str(fontpath)) if fontpath.exists() else None
    lettering_mesh=Mesh()
    for body,y,z,size in (("665",-11.663,FIRST+1.781,.203),("方潤華樓",-10.78,FIRST+1.70,.350)):
        if body!="665" and facefont is None:
            continue
        font=bpy.data.curves.new("front-letter-profile","FONT")
        font.body=body
        if body!="665":
            font.font=facefont
        font.size=size
        font.extrude=.008
        font.bevel_depth=.0033
        real=bpy.data.objects.new("lettering-template",font)
        builder.scene.collection.objects.link(real)
        bpy.context.view_layer.update()
        tmp=real.evaluated_get(bpy.context.evaluated_depsgraph_get())
        outline=tmp.to_mesh()
        lettering_mesh.add([(ENTRY[2]+v.co.z+.043,y+v.co.x,z+v.co.y) for v in outline.vertices],
                           [tuple(poly.vertices) for poly in outline.polygons],"frame")
        tmp.to_mesh_clear()
        bpy.data.objects.remove(real,do_unlink=True)
        bpy.data.curves.remove(font)
    if lettering_mesh.faces:
        builder.add(lettering,lettering_mesh,"signage","L1",P_ENT,"photo_estimated")


def porch(builder):
    z=FIRST
    east=ENTRY[2]
    low,high=-19.02,-12.34
    y0,y1=-18.83,-12.35
    depth=2.34
    shoulder=high+3.03
    q=Mesh()
    q.box(east-depth,east+.14,y0,y1,z-.211,z,"floor")
    builder.add("L1-portal-landing-and-lobby-floor",q,"floor","L1",P_ENT,"photo_estimated","both")
    beam=Mesh()
    beam.box(east-depth,east+.19,low,shoulder,z+2.406,z+2.697,"wall")
    beam.box(east-.343,east+.245,low-.09,shoulder+.06,z+2.554,z+3.366,"mortar")
    beam.box(east-.84,east+.238,low-.09,shoulder+.06,z+3.325,z+3.432,"stone_light")
    beam.box(east+.218,east+.275,low-.092,shoulder+.07,z+2.544,z+2.609,"stone")
    for i in range(10):
        a=low+(shoulder-low)*i/10
        b=low+(shoulder-low)*(i+1)/10
        beam.box(east+.248,east+.270,a+.002,b-.002,z+2.604,z+2.981,"stone_light")
    for k in range(5):
        h=z+2.992+k*.074
        for i in range(65):
            a=low-.07+(shoulder-low)*i/65+.014*(k%2)
            b=low-.07+(shoulder-low)*(i+1)/65+.014*(k%2)
            beam.box(east+.245,east+.266,a+.004,b-.004,h,h+.066,"tile")
    builder.add("L1-gate-flat-cover-tile-fascia-and-sectioned-stone-beam",beam,"beam","L1",
                (P_ENT,P_HIST),"photo_estimated","obstacle")
    frame=Mesh()
    frame.box(east-.39,east+.019,low-.099,low+.264,z-.116,z+2.56,"wall")
    frame.box(EAST-.012,east+.019,high-.072,shoulder-.03,z-.146,z+2.60,"wall")
    for y in (low+.262,high-.073):
        frame.box(east-.068,east+.041,y-.041,y+.042,z+.011,z+2.43,"steel")
        frame.box(east-.060,east+.046,y-.07,y+.066,z,z+.106,"stone_light")
    frame.box(east-.065,east+.038,low+.232,high-.043,z+2.342,z+2.419,"frame")
    frame.box(EAST-.023,east+.034,high-.072,shoulder-.03,z-.76,z+.153,"stone")
    builder.add("L1-gate-stone-end-jambs",frame,"door_frame","L1",P_ENT,"photo_estimated","obstacle")
    leaves=Mesh()
    gate_leaf(leaves,low+.31,east-.091,z,1.27,math.pi*.49)
    gate_leaf(leaves,high-.15,east-.09,z,1.25,math.pi*.52)
    gate_leaf(leaves,high-.205,east-1.31,z,1.17,-math.pi*.50)
    builder.add("L1-open-recessed-metal-folding-gates",leaves,"door","L1",(P_ENT,P_HIST),"photo_estimated","obstacle")
    signage=Mesh()
    for j in range(4):
        z0=z+.99+j*.402
        signage.box(east+.022,east+.044,high+.065,high+.639,z0,z0+.367,"stone_light")
        if j<2:
            signage.box(east+.022,east+.044,high+.662,high+1.211,z0,z0+.367,"stone_light")
        for y in (high+.10,high+.602):
            signage.tube([(east+.037,y,z0+.025),(east+.049,y,z0+.025)],.010,"steel",8)
    signage.box(east+.020,east+.041,high+.661,high+1.067,z+1.69,z+1.95,"stone")
    builder.add("L1-six-wall-plaques-and-house-number-backing",signage,"signage","L1",P_ENT,"photo_estimated")
    inscription(builder,"L1-building-name-and-665-carved-lettering")


def solid_panel(mesh,a,b,c,d,color,thick):
    verts=[a,b,c,d,*[(x,y,z-thick) for x,y,z in (a,b,c,d)]]
    mesh.add(verts,[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],color)


def tiled_roof_plane(builder,key,a,b,c,d,state="photo_estimated"):
    structure=Mesh()
    solid_panel(structure,a,b,c,d,"roof",.19)
    builder.add(key+"-solid-substrate",structure,"roof","ROOF",P_ROOF,state)
    shape=Mesh()
    rows=max(2,math.ceil((math.dist(a,d)+math.dist(b,c))*.5/.279))
    columns=max(3,round(max(math.dist(a,b),math.dist(c,d))/.233))
    def interpolate(u,v):
        p=[a[i]+(b[i]-a[i])*u for i in range(3)]
        q=[d[i]+(c[i]-d[i])*u for i in range(3)]
        return tuple(p[i]+(q[i]-p[i])*v for i in range(3))
    for row in range(rows):
        v0=(row+.021)/rows
        v1=(row+.994)/rows
        for col in range(columns):
            u0=(col+.044)/columns
            um=(col+.500)/columns
            u1=(col+.947)/columns
            frame=[interpolate(x,y) for y in (v0,v1) for x in (u0,um,u1)]
            top=[(x,y,h+(.058 if k%3==1 else .018)) for k,(x,y,h) in enumerate(frame)]
            lower=[(x,y,h+.010) for x,y,h in frame]
            faces=[(0,1,4,3),(1,2,5,4),(6,9,10,7),(7,10,11,8),(0,6,7,1),(1,7,8,2),
                   (2,8,11,5),(5,11,10,4),(4,10,9,3),(3,9,6,0)]
            color="tile" if (row*13+col*3)%17 else "stone_light"
            shape.add([*top,*lower],faces,color)
    builder.add(key+"-individual-patterned-tiles",shape,"roof_tiles","ROOF",P_HIST,"photo_estimated")


def roof(builder):
    z=ROOF_Z
    outside=[(-.34,-14.88),(EAST+.49,-14.88),(EAST+.46,.46),(-.32,.46)]
    a,b,c,d=COURT
    inner=[(a-.058,c-.04),(b+.058,c-.04),(b+.058,d+.039),(a-.058,d+.039)]
    spine=[((i[0]+o[0])*.50,(i[1]+o[1])*.50,z+.76) for i,o in zip(inner,outside)]
    trim=Mesh()
    for i in range(4):
        j=(i+1)%4
        outer_a=(*outside[i],z)
        outer_b=(*outside[j],z)
        inner_a=(*inner[i],z+.125)
        inner_b=(*inner[j],z+.125)
        tiled_roof_plane(builder,f"roof-main-exterior-slope-{i+1}",outer_a,outer_b,spine[j],spine[i])
        tiled_roof_plane(builder,f"roof-main-court-slope-{i+1}",spine[i],spine[j],inner_b,inner_a)
        trim.tube([outer_a,outer_b],.089,"cover",12)
        trim.tube([inner_a,inner_b],.072,"stone",12)
        trim.tube([outer_a,spine[i],inner_a],.076,"stone",14)
        trim.tube([spine[i],spine[j]],.091,"stone",14)
    for j,(x0,x1,y0,y1,height,pitch) in enumerate((
        (WEST-.42,1.31,SOUTH-.41,MAIN_SOUTH+.08,z-.152,.77),
        (WEST-.38,-.26,MAIN_SOUTH-.10,ELBOW+.20,z-.122,.58),
        (NW_X-.30,-.25,ELBOW+.06,NW_Y+.15,z-.083,.43)
    ),1):
        mid=(x0+x1)*.50
        p0=(mid,y0,height+pitch)
        p1=(mid,y1,height+pitch)
        tiled_roof_plane(builder,f"roof-wing-{j}-west",(x0,y1,height),(x0,y0,height),p0,p1)
        tiled_roof_plane(builder,f"roof-wing-{j}-east",(x1,y0,height),(x1,y1,height),p1,p0)
        trim.tube([(x0,y0,height),p0,(x1,y0,height)],.069,"stone",12)
        trim.tube([(x0,y1,height),p1,(x1,y1,height)],.069,"stone",12)
        trim.tube([p0,p1],.075,"stone",12)
    chamfer=Mesh()
    chamfer.prism([(NW_X-.28,NW_Y-.14),(-.17,.39),(-.01,-4.84),(-.01,-8.07),(NW_X-.29,-8.07)],
                  z-.24,z-.072,"roof")
    builder.add("roof-northwest-oblique-wall-cover",chamfer,"roof","ROOF",P_HIST,"inferred")
    builder.add("roof-raised-glazed-ridges-eaves-and-courtyard-edges",trim,"roof_trim","ROOF",P_HIST,"photo_estimated")
