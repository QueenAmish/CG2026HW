"""Editable masonry, glazed bays, gallery and stone entrance of Xichang Hall."""
import math

import bpy
from mathutils import Vector

from metric_geometry import Face, MeshBuffer, Port, basic_rails
from settings_071 import CORE_TOWER,ENTRY,FLOORS,RING,ROOF,level,put


def lite(face, opening, panes, frame_count=3, thickness=.175, material="glass"):
    a,c,z,h=opening.left,opening.right,opening.bottom,opening.head
    q=panes
    for s in (a-.031,c-.030):
        face.band(q,s,s+.064,z-.035,h+.03,thickness-.054,thickness+.061,"frame")
    for at in (z-.034,h-.031):
        face.band(q,a-.035,c+.036,at,at+.064,thickness-.052,thickness+.060,"frame")
    for k in range(1,frame_count):
        s=a+(c-a)*k/frame_count
        face.band(q,s-.024,s+.024,z,h,thickness-.05,thickness+.05,"frame")
    face.band(q,a+.022,c-.022,z+.026,h-.027,thickness,thickness+.019,material)
    face.band(q,a+.01,c-.01,z+(h-z)*.25,z+(h-z)*.25+.032,thickness-.036,thickness+.036,"frame")


def relief(face, q, a, c, z, h, ports, tone="stone_light", front=-.166):
    """Omit the trim from all structural apertures."""
    bounds=sorted({a,c,*[x for p in ports for x in (max(a,p.left),min(c,p.right)) if a<x<c]})
    for lo,hi in zip(bounds,bounds[1:]):
        midpoint=(lo+hi)*.5
        inset=[p for p in ports if p.left<midpoint<p.right]
        if not inset:
            face.band(q,lo,hi,z,h,front,.017,tone)
        else:
            p=inset[0]
            if p.bottom-z>.006:
                face.band(q,lo,hi,z,min(h,p.bottom),front,.017,tone)
            if h-p.head>.006:
                face.band(q,lo,hi,max(z,p.head),h,front,.017,tone)


def stations(name,n,length):
    """Stations are tied to the separate end, curtain and masonry bays in source images."""
    if name=="south-main":
        if n==0:
            return [(.82,8.19,1.0,3.43),(9.49,15.25,1.0,3.43),(15.65,22.13,.13,3.72),
                    (24.17,29.39,.65,3.35),(ENTRY-1.72,ENTRY+1.72,0,3.34),
                    (ENTRY-5.12,ENTRY-1.78,.20,3.32),(ENTRY+1.78,42.48,.20,3.32),
                    (42.77,44.06,.025,3.39)]
        if n==7:
            return [(s,s+2.94,.195,2.75) for s in (1.26,5.29,9.38,15.93,19.29,
                    23.39,26.84,30.28,33.73,37.17,40.64)]
        return [(1.18,3.96,.105,2.85),(7.01,10.09,.77,2.70),(10.64,13.70,.77,2.70),
                (17.09,21.89,.19,3.08),*((s,s+2.48,.75,2.76) for s in (23.91,27.18,30.48,33.79,37.08)),
                (40.62,44.27,.095,2.96)]
    if name=="west-inner":
        if n==0:
            return [(a,a+2.61,.18,3.51) for a in (1.52,4.49,7.50,10.54,13.68,16.50)]
        if n==7:
            return [(a,a+2.74,.225,2.69) for a in (1.30,4.62,8.12,11.61,15.36)]
        return [(.64,2.42,.25,2.91),*((a,a+2.49,.75,2.76) for a in (3.29,6.37,9.45,12.53,15.61)),
                (18.78,19.82,1.02,2.60)]
    if name=="east":
        # From the brick south end to the lighter paired windows close to the north return.
        if n==7:
            return [(4.32,5.37,.71,2.45),(10.12,23.95,.29,2.70),(24.73,26.57,.30,2.70),
                    (27.56,29.36,.60,2.64),(32.63,34.28,.61,2.65)]
        return [(4.17,5.18,1.12,2.45),*((s,s+2.29,.83,2.60) for s in (9.61,12.70,15.79,18.87,21.97)),
                (26.21,28.27,.68,2.77),(29.92,31.49,.68,2.78),(33.65,35.01,.78,2.63)]
    if name=="south-tip":
        return [(1.2,2.15,.98,2.52),(3.11,4.02,.90,2.49),(13.91,14.89,1.03,2.49),(15.48,16.46,1.02,2.46)]
    if name=="north":
        return [(x,x+w,.84 if n!=7 else .36,2.59 if n!=7 else 2.79)
                for x,w in ((2.10,2.34),(6.00,2.82),(10.32,2.73),(14.67,2.65),
                (19.16,2.4),(22.96,2.62),(27.32,2.68),(31.24,2.92),
                (36.21,2.70),(40.54,2.84),(44.76,2.78),(49.18,2.76),
                (53.17,2.74),(56.90,1.66))]
    return [(2.43,4.98,.91,2.67),(6.48,8.43,.90,2.66),(10.12,12.93,.90,2.63),
            (14.46,min(length-.42,17.27),.91,2.65)]


def facade(b,name,face):
    source="XC-EXTERIOR" if name in ("south-main","west-inner") else ("XC-2024AIR" if name in ("east","south-tip") else "XC-INF")
    state="photo_estimated" if source!="XC-INF" else "inferred"
    for n,z in enumerate(FLOORS):
        height=FLOORS[n+1] if n+1<len(FLOORS) else ROOF
        items=stations(name,n,face.length)
        ports=[Port(a,c,z+s,min(height-.12,z+t)) for a,c,s,t in items if c<face.length-.02]
        structural=face.wall(z-.021,height,.33,ports)
        put(b,f"{name}-{level(n)}-perforated-thick-wall",structural,"wall",source,level(n),"obstacle",status=state)
        trim,opening,rails=MeshBuffer(),MeshBuffer(),MeshBuffer()
        for p in ports:
            if n==0 and name=="south-main" and abs((p.left+p.right)*.50-ENTRY)<.2:
                # The paired swing leaves are open and sit in their actual recesses.
                for s in (p.left,p.right-.054):
                    face.band(opening,s,s+.056,p.bottom,p.head+.065,.31,.39,"frame")
                    face.band(opening,s+.01,s+.046,p.bottom+.021,p.head-.049,.38,1.29,"glass")
                face.band(opening,p.left,p.right,p.head-.054,p.head+.068,.31,.398,"frame")
                continue
            if n in range(1,7) and ((name=="south-main" and (p.left>40. or p.left<1.5)) or
                 (name=="west-inner" and p.left<1.)):
                face.band(trim,p.left-.055,p.left+.026,z+.04,p.head+.14,-.106,.12,"stone_light")
                face.band(trim,p.right-.027,p.right+.044,z+.04,p.head+.14,-.106,.12,"stone_light")
                face.band(trim,p.left,p.right,z+.022,z+.105,-.139,.036,"stone")
                face.band(rails,p.left+.025,p.right-.025,z+1.006,z+1.051,-.21,-.145,"metal")
                face.band(rails,p.left+.025,p.right-.025,z+.13,z+.179,-.21,-.145,"metal")
                for j in range(1,max(2,math.ceil((p.right-p.left)/.282))):
                    s=p.left+j*(p.right-p.left)/math.ceil((p.right-p.left)/.282)
                    face.band(rails,s-.023,s+.023,z+.154,z+1.033,-.183,-.146,"metal")
                face.band(opening,p.left+.045,p.left+.091,z+.16,p.head,1.94,2.01,"frame")
                face.band(opening,p.right-.088,p.right-.040,z+.16,p.head,1.94,2.01,"frame")
                if name=="south-main" and p.left<1.5:
                    # The narrow western slot is inset behind a solid return at the outer face.
                    face.band(trim,p.left-.073,p.left+.089,z+.019,p.head,-.225,1.59,"brick")
                    face.band(trim,p.right-.079,p.right+.068,z+.019,p.head,-.127,1.59,"stone")
                continue
            lite(face,p,opening,3 if p.right-p.left<6 else 7)
            face.band(trim,p.left-.094,p.right+.094,p.bottom-.088,p.bottom-.006,-.207,.085,"stone_light")
            if name in ("south-main","west-inner","east") and n in range(1,7) and p.bottom>z+.55 and p.right-p.left>1.9:
                a,c=p.left-.07,p.right+.066
                face.band(trim,a,c,p.bottom-.12,p.bottom-.038,-.409,.022,"stone_light")
                face.band(rails,a,c,p.bottom+.537,p.bottom+.587,-.385,-.315,"stone_light")
                face.band(rails,a,c,p.bottom-.012,p.bottom+.030,-.376,-.33,"stone_light")
                for j in range(7):
                    s=a+(j+.12)*(c-a)/6.24
                    face.band(rails,s,s+.034,p.bottom+.024,p.bottom+.563,-.362,-.33,"ivory")
        if n==7:
            relief(face,trim,.012,face.length-.013,z-.013,height,ports,"stone_light",-.17)
            face.band(trim,.006,face.length-.007,height-.309,height+.074,-.42,.06,"stone_light")
        if name=="south-main" and n<7:
            relief(face,trim,14.91,22.57,z,height,ports,"stone_light",-.479)
            face.band(trim,.011,14.76,height-.387,height-.239,-.162,.001,"brick")
            face.band(trim,22.71,40.30,height-.424,height-.203,-.207,.017,"brick")
            for x in (23.06,26.91,30.18,33.49,36.80,40.01):
                relief(face,trim,x-.116,x+.116,z-.025,height+.027,ports,"brick",-.181)
        if name=="west-inner" and n<7:
            relief(face,trim,18.29,face.length-.014,z,height,ports,"stone_light",-.197)
            face.band(trim,2.52,18.26,height-.387,height-.206,-.145,.022,"brick")
        if name=="east" and n<7:
            relief(face,trim,8.92,32.80,z+.057,height-.49,ports,"stone_light",-.145)
            for x in (9.05,12.55,15.63,18.71,21.81,24.56,28.81,31.94):
                relief(face,trim,x-.118,x+.124,z+.02,height-.07,ports,"brick",-.198)
        if name=="south-tip" and n<7:
            relief(face,trim,.02,12.83,z-.014,height+.012,ports,"stone_light",-.215)
            for k in range(1,8):
                x=1.57*k
                relief(face,trim,x-.004,x+.004,z,height,ports,"joint",-.220)
        if name in ("north","west","south-tip") and n<7:
            start=12.83 if name=="south-tip" else .006
            face.band(trim,start,face.length-.007,height-.355,height-.128,-.122,.02,"stone_dark")
        for role,mesh,obstacle in (("window",opening,"obstacle"),("facade_trim",trim,"obstacle"),("railing",rails,"obstacle")):
            if mesh.faces:
                put(b,f"{name}-{level(n)}-{role}",mesh,role,source,level(n),obstacle,status=state)


def raised_title(b,word,position,size):
    text=bpy.data.curves.new("锡昌堂石门匾额","FONT")
    text.body=word
    text.align_x="CENTER"
    text.size=size
    text.extrude=.032
    text.bevel_depth=.007
    font=bpy.data.fonts.load("C:/Windows/Fonts/simhei.ttf")
    text.font=font
    obj=bpy.data.objects.new(text.name,text)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    data=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh=MeshBuffer()
    x,y,z=position
    mesh.add([(x+v.co.x,y-v.co.z,z+v.co.y) for v in data.vertices],
             [tuple(p.vertices) for p in data.polygons],"stone_dark")
    put(b,"main-entrance-section-sign",mesh,"sign","XC-ENTRY",level(0),status="photo_estimated")
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(data)
    bpy.data.curves.remove(text)
    if font.users==0:
        bpy.data.fonts.remove(font)


def portal(b):
    z=FLOORS[0]
    width=5.88
    head, columns, awning, joints=MeshBuffer(),MeshBuffer(),MeshBuffer(),MeshBuffer()
    for corner in (-1,1):
        x=ENTRY+width*corner
        head.box(x-.586,x+.586,-2.062,.189,z-.008,z+5.56,"stone_light")
        a=ENTRY+3.10*corner
        columns.lathe(a,-1.251,[(z-.011,.543),(z+.032,.555),(z+.23,.509),(z+3.61,.500),(z+3.76,.529)],"stone",48)
        for h in (.37,1.35,2.36,3.32):
            columns.lathe(a,-1.253,[(z+h,.504),(z+h+.014,.505)],"joint",40)
    head.box(ENTRY-width-.58,ENTRY+width+.58,-2.061,.129,z+3.763,z+5.55,"stone_light")
    for k in range(1,15):
        t=ENTRY-width-.585+(2*width+1.17)*k/15
        joints.box(t-.005,t+.005,-2.071,-2.059,z+3.79,z+5.53,"joint")
    for j in (4.11,4.69,5.27):
        joints.box(ENTRY-width-.58,ENTRY+width+.58,-2.071,-2.059,z+j,z+j+.014,"joint")
    for j in range(5):
        l=ENTRY-5.19+10.38*j/5
        c=ENTRY-5.19+10.38*(j+1)/5
        awning.add([(l+.025,-2.92,z+3.638),(c-.025,-2.92,z+3.638),(c-.025,-1.58,z+3.738),(l+.025,-1.58,z+3.738),
                    (l+.025,-2.92,z+3.653),(c-.025,-2.92,z+3.653),(c-.025,-1.58,z+3.753),(l+.025,-1.58,z+3.753)],
                   [(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],"glass")
        awning.tube([(l,-2.92,z+3.632),(l,-1.59,z+3.756),(l,-.282,z+4.34)],.045,"metal",8)
        awning.tube([(l,-2.888,z+3.69),(l,-.082,z+4.442)],.026,"iron",10)
    for y,h in ((-2.911,3.649),(-1.591,3.754)):
        awning.box(ENTRY-5.24,ENTRY+5.24,y-.034,y+.034,z+h-.034,z+h+.032,"frame")
    for name,mesh,role in (("portal-stone-piers-and-lintel",head,"portal"),("portal-two-round-pillars",columns,"column"),
                           ("portal-with-suspended-glass",awning,"canopy"),("portal-ashlar-joints",joints,"facade_trim")):
        put(b,name,mesh,role,"XC-ENTRY",level(0),"obstacle",status="photo_estimated")
    raised_title(b,"锡 昌 堂",(ENTRY,-2.077,z+4.63),.845)


def roof_details(b):
    ring, access, service=MeshBuffer(),MeshBuffer(),MeshBuffer()
    for a,c in zip(RING,RING[1:]+RING[:1]):
        f=Face(a,c)
        f.band(ring,.009,f.length-.010,ROOF-.047,ROOF+.64,-.16,.22,"stone")
        f.band(ring,.009,f.length-.010,ROOF+.621,ROOF+.736,-.197,.24,"stone_light")
    access.box(14.91,22.61,.21,4.72,ROOF-.19,CORE_TOWER,"stone_light")
    access.box(14.68,22.83,-.014,4.88,CORE_TOWER-.078,CORE_TOWER+.201,"lining")
    south=Face((14.68,.005),(22.84,.005))
    for i in range(6):
        z=ROOF+.43+i*.355
        south.band(access,4.17,7.17,z,z+.118,-.313,.015,"stone_dark")
        south.band(access,4.05,7.26,z+.137,z+.249,-.445,.051,"stone_light")
    access.box(29.17,37.87,15.85,19.04,ROOF-.08,ROOF+1.49,"stone_light")
    access.box(29.02,38.02,15.71,19.26,ROOF+1.47,ROOF+1.62,"roof")
    for x,ext in ((15.91,1.56),(19.93,3.70),(22.19,1.79)):
        access.tube([(x,2.45,CORE_TOWER+.124),(x,2.45,CORE_TOWER+ext)],.026,"metal",12)
    for x,y in ((32.93,13.83),(47.84,12.61),(58.32,-8.48),(5.13,14.6)):
        service.box(x-.606,x+.606,y-.431,y+.431,ROOF+.012,ROOF+.825,"equipment")
        for k in range(11):
            zz=ROOF+.21+k*.045
            service.box(x-.437,x+.436,y-.444,y-.416,zz,zz+.018,"frame")
    for name,mesh,role in (("roof-coping-and-parapet",ring,"roof_eave"),("two-roof-cores-and-louvres",access,"roof_detail"),
                           ("roof-equipment-by-bays",service,"roof_equipment")):
        put(b,name,mesh,role,"XC-2024AIR",status="photo_estimated")


def envelope(b):
    names=("south-main","west-inner","south-tip","east","north","west")
    for name,a,c in zip(names,RING,RING[1:]+RING[:1]):
        facade(b,name,Face(a,c))
    portal(b)
    roof_details(b)
