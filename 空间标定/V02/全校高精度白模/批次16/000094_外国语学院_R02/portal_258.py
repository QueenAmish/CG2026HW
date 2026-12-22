"""The west entrance of 258: deep ashlar arch, paired fluted shafts, cornice and two pediments."""
import math
from pathlib import Path

import bpy

from data_258 import (DOC, ENTRY, FU, HEIGHTS, MAIN_Y, PLAN, ROOF, WEST, WEST_ATTIC,
                      WEST_ATTIC_GABLE_WIDTH, WEST_ATTIC_INNER_FIELD_HALF_WIDTH, WEST_STEPS)
from mesh_258 import Face, MeshBuffer
from profiles_258 import arc_runs, facebox, mould, wall_profile


def tapered_grooves(mesh,x,y,z0,z1):
    sides,rows=120,18
    vertices=[]
    for j in range(rows+1):
        t=j/rows
        radius=.263-.037*t+.019*math.sin(pi_times(t))
        z=z0+(z1-z0)*t
        for i in range(sides):
            theta=math.tau*i/sides
            depth=.015*(.5+.5*math.cos(theta*20))**2.3
            r=radius-depth
            vertices.append((x+math.cos(theta)*r,y+math.sin(theta)*r,z))
    faces=[(k*sides+i,k*sides+(i+1)%sides,(k+1)*sides+(i+1)%sides,(k+1)*sides+i)
           for k in range(rows) for i in range(sides)]
    faces.extend([tuple(range(sides-1,-1,-1)),
                  tuple(range(rows*sides,(rows+1)*sides))])
    mesh.add(vertices,faces,"stone_light",True)


def pi_times(t):
    return math.pi*t


def column_group(builder,face,center,z):
    cols=[]
    sources=(WEST,FU,WEST_STEPS)
    for sign,label in ((-1,"left"),(1,"right")):
        pad=MeshBuffer()
        a,b=sorted((center+sign*2.91,center+sign*4.99))
        facebox(pad,face,a-.095,b+.086,z-.52,z-.02,-3.16,-1.28,"stone")
        facebox(pad,face,a,b,z-.02,z+.83,-3.07,-1.33,"stone")
        facebox(pad,face,a-.045,b+.035,z+.80,z+.914,-3.116,-1.29,"stone_light")
        facebox(pad,face,a+.018,b-.018,z+.913,z+.948,-3.081,-1.34,"stone_dark")
        builder.emit(f"west-portal-{label}-shared-podium",label+" end stone base for two shafts",
                     pad,"foundation",sources,"photo_estimated","L1","obstacle",group="258 | 西门廊")
        for i,position in enumerate((3.29,4.32)):
            s=center+sign*position
            x,y,_=face.p(s,z,-2.622)
            column,capital=MeshBuffer(),MeshBuffer()
            column.lathe(x,y,[(z+.946,.337),(z+.992,.337),(z+1.010,.304),
                (z+1.041,.322),(z+1.089,.323),(z+1.127,.280),(z+1.161,.276),
                (z+1.200,.262)],"stone_light",48)
            tapered_grooves(column,x,y,z+1.187,z+5.601)
            capital.lathe(x,y,[(z+5.581,.238),(z+5.617,.251),(z+5.661,.254),
                (z+5.695,.282),(z+5.753,.300),(z+5.815,.306),
                (z+5.876,.292),(z+5.906,.309)],"stone_light",42)
            facebox(capital,face,s-.468,s+.468,z+5.898,z+6.038,-3.034,-2.211,"stone_light")
            facebox(capital,face,s-.441,s+.441,z+6.028,z+6.098,-3.019,-2.224,"stone")
            facebox(capital,face,s-.254,s+.254,z+5.755,z+5.944,-2.916,-2.702,"stone_light")
            for direction in (-1,1):
                s_center=s+direction*.254
                # Volute side cushion and curved low relief carry the face into the abacus.
                profile=((-.013,.129,.101),(-.006,.153,.124),(.019,.165,.137),
                         (.095,.163,.134),(.152,.146,.120),(.190,.130,.109))
                verts=[face.p(s_center+wr*math.cos(i*math.tau/56),
                              z+5.841+hr*math.sin(i*math.tau/56),-2.955+depth)
                       for depth,wr,hr in profile for i in range(56)]
                faces=[(row*56+i,(row+1)*56+i,(row+1)*56+(i+1)%56,row*56+(i+1)%56)
                       for row in range(len(profile)-1) for i in range(56)]
                last=len(verts)-56
                faces.extend((tuple(range(56)),tuple(range(len(verts)-1,last-1,-1))))
                capital.add(verts,faces,"stone_light",True)
                points=[]
                radii=[]
                for step in range(83):
                    t=step/82.
                    theta=t*math.tau*1.36+math.pi*.24
                    r=.147*(1.-t)+.010
                    p=s_center+direction*r*math.cos(theta)
                    h=z+5.841+.83*r*math.sin(theta)
                    points.append(face.p(p,h,-2.974+.007*(1.-t)))
                    radii.append(.0236-.0118*t)
                capital.tube(points,radii,"stone_light",n=12)
                px,py,_=face.p(s_center,z+5.841,-2.973)
                capital.lathe(px,py,[(z+5.831,.013),(z+5.850,.014)],"stone_light",20)
            for bead in range(-4,5):
                cx=s+bead*.050
                b=face.p(cx,z+5.718,-2.931)
                capital.lathe(b[0],b[1],[(z+5.699,.012),(z+5.710,.025),
                                        (z+5.736,.029),(z+5.752,.010)],
                              "stone_light",12)
            key=f"west-portal-{label}-shaft-{i+1}"
            builder.emit(key,key+" actual fluted shaft with taper",
                         column,"column",sources,"photo_estimated","L1","obstacle",
                         group="258 | 西门廊")
            builder.emit(key+"-capital",key+" paired scroll and abacus",
                         capital,"capital",sources,"photo_estimated","L1","obstacle",
                         group="258 | 西门廊")
            cols.append(key)
    return cols


def pediment_mesh(face,mesh,center,width,base,rise,depth0,depth1,open_center=False,field=True):
    a,b=center-width/2,center+width/2
    profile=[(a,base-.04),(b,base-.04),(center,base+rise)]
    if field and not open_center:
        wall_profile(mesh,face,profile,depth0+.052,depth1,"plaster")
    def top(s):
        return base+rise*(1.-abs(s-center)/(width*.5))
    bands=((-.20,.121,-.020,"stone"),(-.101,.127,-.108,"stone_light"),
           (.004,.083,-.186,"stone"),(.064,.047,-.139,"stone_light"))
    if open_center:
        bands=((-.439,.157,-.003,"stone"),(-.285,.143,-.071,"stone_light"),
               (-.148,.166,-.161,"stone_light"),(.010,.079,-.208,"stone"),
               (.073,.049,-.166,"stone_light"))
    for a1,b1 in ((a,center),(center,b)):
        for offset,thick,plane,mat in bands:
            pts=[(a1,top(a1)+offset),(b1,top(b1)+offset),
                 (b1,top(b1)+offset+thick),(a1,top(a1)+offset+thick)]
            wall_profile(mesh,face,pts,depth0+plane,depth1 if open_center else depth0+.195,mat)
    for t in (-1,1):
        side=center+t*width/2
        facebox(mesh,face,side-.076,side+.076,base-.241,base+.135,depth0-.079,
                depth0+.265,"stone_light")


def adapt_text(mesh,face,body,s,z,d,size,bold=False,tilt=0.):
    options = ("msjh.ttc","msyh.ttc","simhei.ttf") if not bold else ("simhei.ttf","msyh.ttc","msjh.ttc")
    path=next((f"C:/Windows/Fonts/{name}" for name in options
               if Path(f"C:/Windows/Fonts/{name}").is_file()),None)
    font=bpy.data.fonts.load(path,check_existing=True) if path else None
    curve=bpy.data.curves.new("editable doorway lettering temporary","FONT")
    if font:
        curve.font=font
    curve.body=body
    curve.align_x="CENTER"
    curve.size=size
    curve.extrude=.018 if size>.20 else .009
    curve.resolution_u=5
    ob=bpy.data.objects.new("local lettering source",curve)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    ev=ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    shaped=ev.to_mesh()
    co,si=math.cos(tilt),math.sin(tilt)
    verts=[face.p(s+xyz.co.x*co-xyz.co.y*si,z+xyz.co.x*si+xyz.co.y*co,d-xyz.co.z)
           for xyz in shaped.vertices]
    if verts:
        mesh.add(verts,[tuple(f.vertices) for f in shaped.polygons],"frame")
    ev.to_mesh_clear()
    bpy.data.objects.remove(ob,do_unlink=True)
    bpy.data.curves.remove(curve)
    if font and font.users==0:
        bpy.data.fonts.remove(font)


def arch_inscription(mesh,face,center,z):
    for i,word in enumerate("外國語學院"):
        v=(i-2)*.836
        adapt_text(mesh,face,word,center+v,z+4.83-.145*v*v,-.730,.482,False,-.218*v)
    title="SCHOOL OF FOREIGN LANGUAGES"
    for i,word in enumerate(title):
        if word==" ":
            continue
        v=(i-(len(title)-1)/2.)*.119
        adapt_text(mesh,face,word,center+v,z+4.379-.110*v*v,-.730,.171,True,-.186*v)


def rear_gate(mesh,face,center,z):
    for side in (-1,1):
        x=center+side*2.367
        facebox(mesh,face,x-.054,x+.054,z,z+3.32,.157,.375,"frame")
        for i in range(9):
            w=x-side*(.031*i)
            facebox(mesh,face,w-.009,w+.009,z+.026,z+3.18,.251,.272,"frame")
        for j in range(14):
            h=z+.137+j*.217
            mesh.tube([face.p(x-side*.29,h,.250),face.p(x-side*.055,h+.184,.25)],.007,"iron",n=6)
    facebox(mesh,face,center-2.399,center+2.399,z+3.105,z+3.18,.131,.38,"frame")
    facebox(mesh,face,center-2.399,center+2.399,z+3.18,z+3.29,.173,.215,"glass_mid")
    facebox(mesh,face,center-2.50,center+2.50,z-.074,z+.008,-1.10,.381,"stone")


def portal(builder):
    face=Face(PLAN[-1],PLAN[0])
    z=HEIGHTS[0]
    s=(MAIN_Y-PLAN[-1][1])/face.u[1]
    sources=(WEST,FU,WEST_STEPS)
    cols=column_group(builder,face,s,z)
    surround,tympanum,pediment,sign,gate= (MeshBuffer() for _ in range(5))
    inner,outer,spring=2.493,3.286,z+3.45
    # Curved ring borne continuously by masonry jambs with horizontal bedding.
    for signum in (-1,1):
        a,b=sorted((s+signum*inner,s+signum*4.68))
        for i in range(12):
            r=i*(3.45/12.)
            facebox(surround,face,a,b,z+r,z+r+3.45/12.,-2.625,.139,"mortar")
            domain=sorted((a+.002,b-.002))
            mid=.5*(a+b)+(-.157 if i%2==0 else .17)
            for k,l in ((domain[0],mid-.004),(mid+.004,domain[1])):
                facebox(surround,face,k,l,z+r+.018,z+r+3.45/12.-.016,-2.645,-2.617,"brick")
    arc_runs(surround,face,s,spring,inner,inner,outer-inner,-2.624,.139,
             "mortar",segments=30,seams=0.)
    for i in range(17):
        a,b=i*math.pi/17.+.003,(i+1)*math.pi/17.-.003
        arx=[(s+w*math.cos(t),spring+w*math.sin(t)) for t,w in
             ((a,inner),(b,inner),(b,outer),(a,outer))]
        wall_profile(surround,face,arx,-2.661,-2.615,"alt" if i in {3,9,14} else "brick")
    # Radial ashlar seams return into the underside of the sloping cornice.
    ridge=z+8.338
    max_u=4.68
    slope=1.349/5.525
    turning=math.atan2(ridge-slope*max_u-spring,max_u)

    def shoulder_point(theta,limit):
        return (s+limit*math.cos(theta),spring+limit*math.sin(theta))

    def roof_limit(theta):
        c,d=abs(math.cos(theta)),math.sin(theta)
        return min(max_u/max(c,1.e-8),(ridge-spring)/(d+slope*c))

    stations=sorted({*(i*math.pi/17 for i in range(18)),turning,math.pi/2,math.pi-turning})
    for i,(a,b) in enumerate(zip(stations,stations[1:])):
        outline=[shoulder_point(a,outer-.005),shoulder_point(b,outer-.005),
                 shoulder_point(b,roof_limit(b)),shoulder_point(a,roof_limit(a))]
        wall_profile(surround,face,outline,-2.626,.122,"mortar")
        p,q=a+.0018,b-.0018
        outline=[shoulder_point(p,outer-.004),shoulder_point(q,outer-.004),
                 shoulder_point(q,roof_limit(q)-.009),shoulder_point(p,roof_limit(p)-.009)]
        wall_profile(surround,face,outline,-2.648,-2.616,"brick" if i%7!=1 else "alt")
    zlow=spring+inner+.047
    zhigh=z+7.36
    for width_low,width_high,front,mat in ((.151,.375,-2.688,"stone"),
                                         (.107,.287,-2.732,"stone_light")):
        wedge=[(s-width_low,zlow),(s+width_low,zlow),
               (s+width_high,zhigh),(s-width_high,zhigh)]
        wall_profile(surround,face,wedge,front,-2.630,mat)
    ring=[(s-inner+.043,z+3.095),(s+inner-.043,z+3.095)]
    ring.extend((s+(inner-.016)*math.cos(math.pi*i/35),
                  spring+(inner-.018)*math.sin(math.pi*i/35)) for i in range(36))
    wall_profile(tympanum,face,ring,-.702,-.27,"plaster")
    pediment_mesh(face,pediment,s,11.05,z+7.391,1.349,-3.055,.123,open_center=True)
    for t in (-1,1):
        a,b=sorted((s+t*2.79,s+t*5.064))
        mould(pediment,face,a,b,[(-2.952,z+6.035),(.202,z+6.036),(.206,z+6.216),
             (-2.989,z+6.216),(-2.989,z+6.108),(-2.952,z+6.089)],"stone_light")
        mould(pediment,face,a-.020,b+.020,[(-3.013,z+6.212),(.202,z+6.213),(.198,z+6.384),
             (-2.905,z+6.384),(-2.973,z+6.297),(-3.013,z+6.287)],"stone")
        mould(pediment,face,a,b,[(-2.892,z+6.363),(.194,z+6.362),(.217,z+6.618),
             (-2.990,z+6.621),(-2.978,z+6.517),(-2.892,z+6.45)],"stone_light")
        facebox(pediment,face,a-.033,b+.033,z+6.619,z+6.891,-3.023,.20,"stone_light")
        facebox(pediment,face,a,b,z+6.881,z+7.053,-2.944,.209,"stone_dark")
    arch_inscription(sign,face,s,z)
    rear_gate(gate,face,s,z)
    result=[("west-portal-voussoirs",surround,"portal"),
            ("west-portal-pediment",pediment,"canopy"),
            ("west-portal-tymphanum",tympanum,"portal"),
            ("west-portal-inscription",sign,"sign"),
            ("west-portal-folded-doors",gate,"door")]
    for key,mesh,role in result:
        builder.emit(key,key,mesh,role,sources,"photo_estimated","L1",
                     "obstacle" if key!="west-portal-folded-doors" and role!="sign" else None,
                     group="258 | 西门廊")
    return cols


def crest(builder):
    face=Face(PLAN[-1],PLAN[0])
    s=face.length*.5
    gable,logo=MeshBuffer(),MeshBuffer()
    base,rise=ROOF-.130,1.16
    width=WEST_ATTIC_GABLE_WIDTH
    pediment_mesh(face,gable,s,width,base,rise,-.558,.485,field=False)
    inner=WEST_ATTIC_INNER_FIELD_HALF_WIDTH
    eaves=base+rise*(1.-inner/(width*.5))
    outline=[(s-inner,HEIGHTS[-1]+.014),(s+inner,HEIGHTS[-1]+.014),
             (s+inner,eaves-.070),(s,base+rise-.070),(s-inner,eaves-.070)]
    wall_profile(gable,face,outline,-.310,.243,"plaster")
    crest_z=HEIGHTS[5]+2.552
    for radius,tube in ((.904,.033),(.824,.024),(.655,.017)):
        logo.tube([face.p(s+radius*math.cos(k*math.tau/80),crest_z+radius*math.sin(k*math.tau/80),-.326)
                   for k in range(81)],tube,"ridge",n=9)
    for a in (-.42,-.19,.18,.42):
        r=.62*math.sqrt(max(0,1.-(a/.655)**2))
        logo.tube([face.p(s-r,crest_z+a,-.339),face.p(s+r,crest_z+a,-.339)],.025,"ridge",n=8)
    for sign in (-1,1):
        coords=[face.p(s+sign*.40*math.sin(math.pi*k/42),crest_z-.628+1.256*k/42.,-.336)
                for k in range(43)]
        logo.tube(coords,.027,"ridge",n=8)
    logo.tube([face.p(s,crest_z-.619,-.34),face.p(s,crest_z+.619,-.34)],.028,"ridge",n=8)
    wall_profile(logo,face,[(s-.308,crest_z-.212),(s-.183,crest_z+.277),
                             (s+.12,crest_z+.277),(s+.31,crest_z+.151),
                             (s+.162,crest_z-.292),(s-.093,crest_z-.294)],
                 -.386,-.314,"ridge")
    builder.emit("west-attic-pediment","Upper pediment, distinct from the entrance",
                 gable,"facade_trim",(DOC,WEST,FU,WEST_ATTIC),"photo_estimated","L6","obstacle",
                 group="258 | 西门廊")
    builder.emit("west-attic-crest","Relief school crest with globe and sash",logo,"sign",(WEST,FU),
                 "photo_estimated","L6",None,group="258 | 西门廊")
