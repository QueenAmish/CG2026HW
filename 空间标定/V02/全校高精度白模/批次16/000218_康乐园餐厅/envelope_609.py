"""The rectilinear kitchen wing and glazed waterfront dining wing of 609."""
import math
from pathlib import Path

import bpy
from mathutils import Vector

from metric_geometry import Face, MeshBuffer, Port
from layout_609 import B1, B2


TOP = 20.91
L1 = "L1"
L2 = "L2"
MEDIA = "K609-LAKE-2026"
AERIAL = "K609-ROOF"
INFER = "K609-GAP"
PHOTO = "observed_tier_display_dims_inferred"
UNKNOWN = "inferred"
ENTRY_X = 43.32


def mesh(builder, key, buffer, role, level="", source=INFER, state=UNKNOWN, walk=None):
    return builder.emit(key,key,buffer,role,(source,),state,level,walk)


def rectangular_lite(face, port, tall=False, depth=.119):
    p=port
    window=MeshBuffer()
    span=p.right-p.left
    n=max(1,round(span/(1.05 if tall else 1.16)))
    for i in range(n+1):
        at=p.left+span*i/n
        face.band(window,max(p.left,at-.026),min(p.right,at+.026),p.bottom,p.head,depth-.057,depth+.016,"frame")
    for z in (p.bottom,p.head-.055,p.bottom+(p.head-p.bottom)*.64):
        face.band(window,p.left,p.right,z,z+.054,depth-.056,depth+.013,"frame")
    for i in range(n):
        a,b=p.left+span*i/n,p.left+span*(i+1)/n
        face.band(window,a+.029,b-.029,p.bottom+.055,p.head-.054,depth,depth+.018,"glass_light")
    face.band(window,p.left-.035,p.right+.034,p.bottom-.075,p.bottom-.012,-.077,.194,"stone")
    return window


def portal(face, port):
    q=MeshBuffer()
    p=port
    for i,span in enumerate((p.left+.04,p.right-.10)):
        f=max(p.left,span-.005)
        face.band(q,f,f+.061,p.bottom,p.head,0,.237,"frame")
        face.band(q,f,f+.052,p.bottom+.026,p.head-.054,.13,1.18,"frame")
        face.band(q,f+.007,f+.046,p.bottom+.17,p.head-.09,.199,1.117,"glass_mid")
        y=.75 if i==0 else .84
        face.band(q,f-.030,f+.072,p.bottom+1.03,p.bottom+1.07,y,y+.14,"iron")
    face.band(q,p.left,p.right,p.head-.08,p.head+.002,-.018,.237,"frame")
    face.band(q,p.left-.13,p.right+.13,p.head+.002,p.head+.152,-.095,.28,"stone_light")
    face.band(q,p.left-.08,p.right+.08,p.bottom-.04,p.bottom,-.34,.23,"stone")
    return q


def stepped_sills(face, bars, z, depth):
    q=MeshBuffer()
    for a,b in bars:
        face.band(q,a,b,z-.029,z+.143,-depth,.014,"stone")
        face.band(q,a,b,z+.143,z+.183,-depth-.013,.014,"stone_light")
    return q


def bank_ac(face, face_len, base):
    q=MeshBuffer()
    for i in range(5):
        x=3.4+(face_len-7.6)*i/4
        for u in (x-.34,x+.34):
            face.band(q,u-.024,u+.024,base-.444,base-.399,-.44,.05,"iron")
            face.prism(q,[(u-.022,base-.439),(u+.022,base-.439),(u+.022,base-.238),(u-.022,base-.238)],-.072,.014,"iron")
        face.band(q,x-.431,x+.431,base-.405,base+.083,-.425,-.047,"light")
        face.band(q,x-.390,x+.364,base-.374,base+.048,-.445,-.425,"stone")
        center=(x-.155,base-.159)
        for t in (0.056,.09,.135,.168):
            face.line(q,[(center[0]+t*math.cos(j*math.tau/26),center[1]+t*math.sin(j*math.tau/26))
                         for j in range(27)],.009,"frame",-.450,n=6)
        for j in range(6):
            ang=j*math.tau/6
            face.line(q,[center,(center[0]+.159*math.cos(ang),center[1]+.159*math.sin(ang))],
                      .010,"iron",-.453,n=6)
        face.line(q,[(x+.424,base-.126),(x+.497,base-.126),(x+.559,base-.322),
                     (x+.630,base-.343),(x+.891,base-.274)],.019,"lining",-.136,n=7)
    return q


def around(builder, ring):
    # Put the interior left of every elevation, regardless of source winding.
    if sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(ring,ring[1:]+ring[:1]))<0:
        ring=list(reversed(ring))
    for k,(p0,p1) in enumerate(zip(ring,ring[1:]+ring[:1])):
        cx=(p0[0]+p1[0])/2
        cy=(p0[1]+p1[1])/2
        f=Face(p0,p1)
        n=f.length
        name=("lake" if abs(cy-14)<.30 and cx<15 else
              "west_end" if abs(cx)<.32 else
              "road_front" if abs(cy+5)<.30 else
              "north_main" if cy>26 else
              "east_end" if cx>55 else
              "south_dining" if cy<.6 and 2<cx<22 else
              "return")
        source=MEDIA if name=="lake" else INFER
        for level,z,top in ((L1,B1,B2),(L2,B2,TOP)):
            key=f"{level}-{name}-{k}"
            tall=name in {"lake","south_dining","road_front"}
            door_specs=[]
            if name=="road_front" and level==L1:
                local=(ENTRY_X-p0[0])/(p1[0]-p0[0])*n
                door_specs=[Port(local-1.28,local+1.28,z,z+2.61)]
            spacing=7.20 if name=="lake" else (4.3 if tall else 4.75)
            bay=max(1,round(n/spacing))
            w=n/bay-(.22 if name=="lake" else .83)
            slots=[]
            for i in range(bay):
                center=(i+.5)*n/bay
                a,b=max(.42,center-w*.5),min(n-.42,center+w*.5)
                if b-a<.80 or any(p.left-.18<b and a<p.right+.18 for p in door_specs):
                    continue
                # The upper curved dining grotto has one independent recessed sash line.
                if level==L2 and name=="lake" and min(f.p(a,0)[0],f.p(b,0)[0])<12.55:
                    continue
                slots.append(Port(a,b,z+(.21 if name=="lake" and level==L1 else .73),z+(2.83 if tall else 2.63)))
            combined=slots+door_specs
            if level==L2 and name=="lake":
                curve_ends=sorted((f.length*(.14-p0[0])/(p1[0]-p0[0]),
                                   f.length*(12.42-p0[0])/(p1[0]-p0[0])))
                combined.append(Port(*curve_ends,z+.05,z+3.59))
            wall=f.wall(z,top,.258,combined)
            mesh(builder,key+"-wall",wall,"wall",level,source,PHOTO if name=="lake" else UNKNOWN,"obstacle")
            for i,slot in enumerate(slots):
                mesh(builder,f"{key}-casement-{i+1}",rectangular_lite(f,slot,tall),"window",level,source,
                     PHOTO if name=="lake" else UNKNOWN,"obstacle")
            for door in door_specs:
                mesh(builder,"south-door-open-glazed-pair",portal(f,door),"door",level,INFER,UNKNOWN,"obstacle")
            if name!="return":
                beam=stepped_sills(f,[(.014,n-.02)],top-.26,.123 if tall else .063)
                mesh(builder,key+"-edge-fascia-seam-and-drip",beam,"facade_trim",level,source)
        if name=="lake":
            mesh(builder,"lake-visible-ac-cassettes-grilles-and-wall-lines",bank_ac(f,n,B2-.265),"equipment",L2,MEDIA,PHOTO)


def bowed_lakeside_window(builder):
    glass,close,top,hardware=MeshBuffer(),MeshBuffer(),MeshBuffer(),MeshBuffer()
    segments=12
    xs=[.14 + i*(12.42-.14)/segments for i in range(segments+1)]
    coords=[(x,13.97-.80*(2*i/segments-1)**2) for i,x in enumerate(xs)]
    for i,(a,b) in enumerate(zip(coords,coords[1:])):
        f=Face(a,b)
        p=Port(.014,f.length-.015,B2+.57,B2+3.44)
        part=rectangular_lite(f,p,False,.024)
        glass.merge(part,lambda x,y,z:(x,y,z))
        f.band(close,.002,f.length-.002,B2,B2+.61,-.03,.122,"mortar")
        f.band(top,.001,f.length,B2+3.40,TOP,-.053,.162,"stone")
        x,y=a
        hardware.box(x-.024,x+.024,y-.062,y+.061,B2+.44,B2+3.57,"frame")
    for i,(x,y) in enumerate((coords[0],coords[-1])):
        close.box(x-.029,x+.03,y,14.06,B2+.04,B2+3.61,"lining")
    mesh(builder,"banquet-arc-twelve-real-window-segments",glass,"window",L2,"K609-BANQUET-2026",PHOTO,"obstacle")
    mesh(builder,"banquet-arc-low-wall-and-return",close,"wall",L2,"K609-BANQUET-2026",PHOTO,"obstacle")
    mesh(builder,"banquet-arc-ceiling-join",top,"facade_trim",L2,"K609-BANQUET-2026",PHOTO)
    mesh(builder,"banquet-arc-mullion-reinforcement",hardware,"window_frame",L2,"K609-BANQUET-2026",PHOTO,"obstacle")


def roof_details(builder,ring):
    fascia,expansion,service,sky=MeshBuffer(),MeshBuffer(),MeshBuffer(),MeshBuffer()
    for a,b in zip(ring,ring[1:]+ring[:1]):
        f=Face(a,b)
        f.band(fascia,.002,f.length-.002,TOP-.11,TOP+.39,-.025,.216,"roof")
        f.band(fascia,.002,f.length-.002,TOP+.387,TOP+.459,-.091,.259,"stone")
    mesh(builder,"flat-roof-parapet-with-flat-coping",fascia,"roof_edge","",AERIAL,PHOTO)
    for k in (1,6,11,16,21,26):
        expansion.box(k,k+.028,.26,13.72,TOP+.006,TOP+.019,"joint")
    for k in (1,4,7,10,13):
        expansion.box(.26,28.70,k,k+.025,TOP+.009,TOP+.020,"joint")
    expansion.box(31,54.5,14.9,15.30,TOP+.012,TOP+.073,"lining")
    mesh(builder,"roof-expansion-joints-and-overlap-caps",expansion,"roof_detail","",AERIAL,PHOTO)
    service.box(43.1,49.3,20.2,24.9,TOP,TOP+1.44,"brick")
    service.box(42.98,49.42,20.08,25.04,TOP+1.44,TOP+1.54,"roof")
    service.box(42.93,43.099,21.03,22.08,TOP+.12,TOP+1.29,"frame")
    for p,q in ((31.6,22.2),(37.2,24.45),(49.9,26.10),(52.15,19.27)):
        service.box(p-.33,p+.34,q-.34,q+.36,TOP,TOP+.11,"stone")
        service.box(p-.26,p+.27,q-.28,q+.28,TOP+.11,TOP+.94,"metal")
        for k in range(5):
            service.box(p-.296,p+.296,q-.289,q-.27,TOP+.24+k*.13,TOP+.278+k*.13,"stone_dark")
        service.box(p-.31,p+.31,q-.34,q+.33,TOP+.94,TOP+1.016,"lining")
    mesh(builder,"roof-service-cabin-ducts-and-plant",service,"roof_equipment","",AERIAL,PHOTO)
    sky.box(33.8,48.4,3.8,14.18,TOP,TOP+.17,"stone")
    sky.box(33.98,48.18,4.03,13.92,TOP+.17,TOP+.37,"ivory")
    for i in range(11):
        x=34.2+i*1.35
        sky.box(x,x+.039,4.13,13.76,TOP+.365,TOP+.404,"stone")
    mesh(builder,"roof-light-toned-raised-panel-and-borders",sky,"roof_detail","",AERIAL,PHOTO)


def entry_sign(builder):
    available=Path("C:/Windows/Fonts/msyh.ttc")
    if not available.is_file():
        return
    sign=bpy.data.curves.new("Chinese 609 title","FONT")
    sign.body="康乐园餐厅"
    sign.align_x="CENTER"
    sign.size=.37
    sign.extrude=.022
    font=bpy.data.fonts.load(str(available),check_existing=True)
    sign.font=font
    obj=bpy.data.objects.new("south 609 temporary glyphs",sign)
    builder.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    geom=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    coords=[(ENTRY_X+v.co.x,-6.955-v.co.z,B1+3.25+v.co.y) for v in geom.vertices]
    shapes=MeshBuffer()
    shapes.add(coords,[tuple(p.vertices) for p in geom.polygons],"frame")
    mesh(builder,"restaurant-name-editable-glyphs",shapes,"sign",L1,"K609-ID")
    bpy.data.meshes.remove(geom)
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.curves.remove(sign)
    if font.users<=1:
        bpy.data.fonts.remove(font,do_unlink=True)
