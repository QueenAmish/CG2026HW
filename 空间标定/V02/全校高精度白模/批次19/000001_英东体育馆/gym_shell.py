"""302 building envelope and roof assemblies from the survey drawing and the same gym photographs."""
from __future__ import annotations

import math
from pathlib import Path

import bpy
import numpy as np

from mesh_tools import Geometry


L1=16.60
L2=20.20
BASE=15.50
SOUTH=("FAC-S24","FAC-S21","FAC-PORT24","FAC-HIST","CAD-24")
NORTH=("CAD-24","AIR-21","INT-26-V","NEW-PLAN")
EAST=("CAD-24","ORTHO-G","AIR-21","FAC-HIST","NEW-PLAN")
WEST=("CAD-24","ORTHO-G","AIR-24","FAC-HIST","NEW-PLAN")
HALL=("INT-25-V","INT-25-W","INT-26-V","VID-25","VID-23","HALL-25-B")
ROOF=("CAD-24","ORTHO-G","AIR-21","FAC-S24","INT-26-V","VID-25")


def cut(center,width,z0,z1):
    return (center-width*.5,center+width*.5,z0,z1)


def cladding(m,ident,axis,c,span,z_min,z_max,side,apertures,sources,state):
    # Keep the brick leaf as geometry, with the openings transferred from its supporting wall.
    b=Geometry()
    u0,u1=span
    lower,upper=sorted((c-side*.003,c+side*.0175))
    row=0
    z=z_min
    brick=.244
    mortar=.009
    height=.0666
    while z<z_max-.01:
        hi=min(z+height-mortar,z_max)
        if hi-z<.012:
            break
        reserved=[(a-.012,b+.012) for a,b,p,q in apertures if p<hi and q>z]
        intervals=[(u0+.01,u1-.01)]
        for a,bound in reserved:
            adjusted=[]
            for l,r in intervals:
                if bound<=l or a>=r:
                    adjusted.append((l,r))
                else:
                    if a>l:
                        adjusted.append((l,a))
                    if bound<r:
                        adjusted.append((bound,r))
            intervals=adjusted
        offset=(row%2)*brick*.5
        for left,right in intervals:
            i=math.floor((left-u0-offset)/brick)
            x=u0+offset+i*brick
            while x<right:
                a,bound=max(x+.0045,left),min(x+brick-.0045,right)
                if bound-a>.014:
                    m.bar(b,axis,a,bound,lower,upper,z,hi)
                x+=brick
        row+=1
        z+=height
    m.save_mesh(ident,b,"brick_facing","brick","outer",sources,state=state,
                props={"course_height_m":height,"running_bond_scale_m":brick,"face_depth_m":.0175})


def shell_wall(m,ident,axis,center,extents,high,windows,doors,sources,side,*,state="inferred",sills=True,skin=True):
    depth=.31 if "MAIN" not in ident else .41
    span=[(a,b,c,d) for a,b,c,d,_ in windows]
    ds=[item[1] for item in doors]
    m.wall(ident,axis,center,extents,(BASE,high),depth,span+ds,"outer",sources,state=state)
    edge=center+side*depth*.5
    for i,(a,b,z0,z1,n) in enumerate(windows,1):
        m.window(f"{ident}-W{i:02d}",axis,edge-side*.102,(a,b,z0,z1),n,"outer",sources,
                 sill=(edge,side) if sills else None,state=state)
    for suffix,box,leaves,opens_in in doors:
        m.door(f"{ident}-{suffix}",axis,center+side*.024,box,"outer",sources,leaves=leaves,
               into=-side if opens_in else side,state=state)
    if skin:
        cladding(m,ident+"-BRICK",axis,edge,extents,16.37,high-.07,side,span+ds,sources,state)
    # Two-piece plinth and drip ledge. Entry apertures stay open to their bottom edge.
    trim=Geometry()
    intervals=[(extents[0]+.015,extents[1]-.015)]
    for a,b,_,_ in ds:
        new=[]
        for l,r in intervals:
            if b<l or a>r:
                new.append((l,r))
            else:
                if a-.04>l:
                    new.append((l,a-.04))
                if b+.04<r:
                    new.append((b+.04,r))
        intervals=new
    for a,b in intervals:
        n0,n1=sorted((edge-side*.03,edge+side*.056))
        m.bar(trim,axis,a,b,n0,n1,15.60,16.53)
        n0,n1=sorted((edge-side*.015,edge+side*.080))
        m.bar(trim,axis,a,b,n0,n1,16.49,16.55)
    m.save_mesh(ident+"-BASE-COURSES",trim,"wall_base","stone","outer",sources,state=state)


def south_piers(m):
    shafts,bases,tops=Geometry(),Geometry(),Geometry()
    coords=[-18.05,-12.18,-6.09,0.,6.09,12.18,18.05]
    for i,u in enumerate(coords):
        width=.61 if i not in (0,6) else .67
        x0,x1=u-width*.5,u+width*.5
        bottom=23.43 if i==3 else 16.09
        first=[(-15.42,bottom),(-16.105,bottom),(-16.105,25.58),
               (-15.71,26.76),(-15.42,26.76)]
        shafts.wall_prism("v",x0,x1,first)
        if i!=3:
            bases.box(x0-.061,x1+.061,-16.175,-15.32,15.64,16.57)
        tops.wall_prism("v",x0+.018,x1-.018,[(-16.115,25.55),(-15.695,26.735),
                         (-15.653,26.745),(-16.052,25.56)])
    m.save_mesh("302-S-PIER-SHAFTS",shafts,"column","brick","outer",SOUTH,state="photo_estimated",
                props={"detail":"中央五条砖肋及两端边柱。中央短肋止于馆名前面上方，其他落座。靠檐帽顶端斜收。"})
    m.save_mesh("302-S-PIER-PLINTHS",bases,"column_base","stone","outer",SOUTH,state="photo_estimated")
    m.save_mesh("302-S-PIER-HEAD-LIPS",tops,"column_head","trim","outer",SOUTH,state="photo_estimated")
    m.control("302-S-PIER-PLINTHS",0)


def lettering(m,ident,text,u,v,z,width,thickness,layer,sources,*,room=None):
    c=bpy.data.curves.new(ident+" profile","FONT")
    c.body=text
    c.align_x="CENTER"
    c.extrude=thickness
    c.bevel_depth=.004
    c.bevel_resolution=2
    for path in ("C:/Windows/Fonts/simkai.ttf","C:/Windows/Fonts/msjh.ttc","C:/Windows/Fonts/msyh.ttc"):
        if Path(path).is_file():
            try:
                c.font=bpy.data.fonts.load(path,check_existing=True)
                break
            except RuntimeError:
                continue
    obj=bpy.data.objects.new(ident+" temp",c)
    m.scene.collection.objects.link(obj)
    view=bpy.context.evaluated_depsgraph_get()
    view.update()
    shape=Geometry()
    evaluated=obj.evaluated_get(view)
    tmp=evaluated.to_mesh()
    try:
        pts=[ver.co.copy() for ver in tmp.vertices]
        if not pts:
            return
        low,high=min(p.x for p in pts),max(p.x for p in pts)
        bottom,top=min(p.y for p in pts),max(p.y for p in pts)
        scale=width/(high-low)
        shape.add([(u+(p.x-(low+high)*.5)*scale,v-p.z*scale,z+(p.y-(bottom+top)*.5)*scale)
                  for p in pts],[list(poly.vertices) for poly in tmp.polygons])
    finally:
        evaluated.to_mesh_clear()
        bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.curves.remove(c)
    m.save_mesh(ident,shape,"signage","frame",layer,sources,state="photo_estimated",room=room)


def doors_and_piers(m,site):
    for k,x in [("E",22.00),("W",-22.03)]:
        z0=site.height(x-2.1,-17.24)-.15
        pads,piers,beam=Geometry(),Geometry(),Geometry()
        for s in (-1,1):
            x0=x+s*2.18
            pads.box(x0-.34,x0+.34,-17.61,-16.96,z0-.12,z0+.36)
            piers.box(x0-.23,x0+.23,-17.52,-17.06,z0+.23,19.37)
        beam.box(x-2.56,x+2.56,-17.64,-15.20,19.27,19.46)
        beam.box(x-2.58,x+2.58,-17.64,-17.415,19.36,19.92)
        beam.box(x-2.58,x-2.36,-17.61,-15.18,19.42,19.90)
        beam.box(x+2.36,x+2.58,-17.61,-15.18,19.42,19.90)
        beam.box(x-2.61,x+2.61,-17.69,-17.37,19.868,19.953)
        names=("FAC-PORT24","FAC-S21","FAC-HIST")
        m.save_mesh(f"302-S-PORTAL-{k}-SOCKET",pads,"column_base","stone","outer",names,state="photo_estimated")
        m.save_mesh(f"302-S-PORTAL-{k}-PIERS",piers,"column","coping","outer",names,state="photo_estimated",walk="obstacle")
        m.save_mesh(f"302-S-PORTAL-{k}-BEAM",beam,"canopy","coping","outer",names,state="photo_estimated",walk="obstacle")
        m.box(f"302-S-PORTAL-{k}-DRIP",(x-2.54,x+2.54,-17.65,-17.49,19.255,19.293),
              "canopy_drip","frame","outer",names,state="photo_estimated")
        m.box(f"302-S-PORTAL-{k}-THRESHOLD",(x-1.27,x+1.27,-15.46,-15.18,16.512,16.60),
              "threshold","trim","stairs",names,state="photo_estimated",walk="support")
    m.box("302-S-PLAQUE-STONE",(-3.58,3.58,-15.588,-15.424,21.55,22.72),"sign","coping","outer",SOUTH,state="photo_estimated")
    lettering(m,"302-S-PLAQUE-GLYPH","館 育 體 東 英",0,-15.597,22.14,5.8,.018,"outer",SOUTH)


def span_windows(spans, heights, n=4):
    return [(a,b,heights[0],heights[1],n) for a,b in spans]


def build_walls(m,site):
    f=m.design["facades"]
    north_windows=span_windows(f["north"]["high_windows_m"],f["north"]["high_window_z_m"],5)
    south_windows=span_windows(f["south"]["main_window_spans_m"],f["south"]["main_window_z_m"],5)
    shell_wall(m,"302-S-MAIN","u",-15.45+.205,(-18.19,18.19),26.82,south_windows,[],SOUTH,-1,state="photo_estimated")
    ns_open=cut(0,2.30,L1,19.09)
    shell_wall(m,"302-N-MAIN","u",15.45-.205,(-18.19,18.19),26.82,north_windows,[("B-ACCESS",ns_open,2,True),
                    ("SIDE-EGRESS",cut(14.45,2.08,L1,19.18),2,True)],NORTH,1)
    for side,s,names in [("W",-1,WEST),("E",1,EAST)]:
        wing=sorted((s*18.19,s*30.00))
        spans=[(a,b) for a,b in f["south"]["mid_wing_windows_m"] if s*(a+b)>0]
        head=25.54 if s<0 else 25.47
        entry_c=-22.03 if s<0 else 22.00
        sw=span_windows(spans,(21.55,22.83),4)+span_windows(spans,(24.37,24.85),5)
        outer_span=(-29.69,-25.00) if s<0 else (24.58,29.68)
        sw+=[(*outer_span,17.82,18.70,5)]
        shell_wall(m,f"302-S-{side}-WING","u",-15.295,wing,head,sw,
                   [("PORTAL",cut(entry_c,2.73 if s>0 else 2.57,L1,19.125),2,True)],SOUTH,-1,state="photo_estimated")
        p=([(-29.64,-24.05),(-23.67,-18.56)] if s<0 else [(18.78,23.9),(24.31,29.65)])
        wn=span_windows(p,(21.55,22.72),4)+span_windows(p,(24.2,24.70),5)
        wn+=[(*p[-1 if s<0 else 0],18.02,18.72,4)]
        shell_wall(m,f"302-N-{side}-WING","u",15.295,wing,head,wn,[],names+(NORTH[0],),1)
        facade=f["east" if s>0 else "west"]
        p=facade["main_L2_spans"]
        windows=span_windows(p,(21.55,22.82),4)+span_windows(p,(24.18,24.73 if s>0 else 24.57),4)
        windows+=span_windows([p[k] for k in ((0,2,4) if s>0 else (0,2,3))],(17.78,18.64),4)
        side_door=-6.84 if s>0 else -6.86
        ed=[("LEVEL2-DOOR",cut(side_door,1.70,L2,22.66),2,True)]
        shell_wall(m,f"302-{side}-WING-END","v",s*(30.15-.155),(-15.43,15.43),head,windows,ed,names,s)
    # The north extension has shallow shoulders and a separate outer wall and roof.
    shell_wall(m,"302-B-NORTH","u",23.56-.155,(-9.23,8.75),20.24,
               [(-7.43,-3.82,17.95,19.065,4),(3.72,7.27,17.96,19.05,4)],
               [("SUPPORT-DOOR",cut(0,1.75,L1,19.185),1,True)],NORTH,1)
    for side,s,u in [("W",-1,-9.25),("E",1,8.77)]:
        shell_wall(m,f"302-B-{side}-RETURN","v",u-s*.155,(17.12,23.55),20.24,
                   [(18.36,21.46,18.04,19.18,4)] if s<0 else [(19.32,22.24,18.16,19.04,4)],[],NORTH,s)
    for side,s,x,inner in [("W",-1,-13.30,-9.25),("E",1,12.89,8.77)]:
        shell_wall(m,f"302-B-{side}-SHOULDER","u",16.995,sorted((x,inner)),20.24,
                   [],[],NORTH,1)
        shell_wall(m,f"302-B-{side}-CHEEK","v",x-s*.155,(15.44,17.14),20.24,
                   [],[],NORTH,s)
    south_piers(m)
    doors_and_piers(m,site)
    m.control("302-N-MAIN",7)
    m.control("302-E-WING-END",5)
    m.control("302-B-NORTH",1)


def roof_z(v):
    return 29.53-1.07*abs(v-.10)/(15.60 if v>=.10 else 15.80)


def sloped_strip(g,u0,u1,v0,v1,height,thickness):
    corners=[(u0,v0),(u1,v0),(u1,v1),(u0,v1)]
    g.extrude([(x,y,roof_z(y)+height-thickness) for x,y in corners],
              [(x,y,roof_z(y)+height) for x,y in corners])


def gutter(g, ends, low_height, radius=.071):
    g.tube((ends[0][0],ends[0][1],low_height),(ends[1][0],ends[1][1],low_height),radius,12)


def parapet(m,key,x0,x1,v0,v1,z,skip_axis=None):
    concrete,metal,base=Geometry(),Geometry(),Geometry()
    for side,coords in [("S",(x0,x1,v0,v0+.18)),("N",(x0,x1,v1-.18,v1)),
                        ("W",(x0,x0+.18,v0+.18,v1-.18)),("E",(x1-.18,x1,v0+.18,v1-.18))]:
        if side==skip_axis:
            continue
        a,b,c,d=coords
        concrete.box(a,b,c,d,z-.036,z+.290)
        metal.box(a-.035,b+.035,c-.035,d+.035,z+.284,z+.337)
        base.box(a-.10,b+.10,c-.095,d+.095,z-.034,z+.115)
    m.save_mesh(key+"-PARAPETS",concrete,"roof_parapet","wall","roof",ROOF)
    m.save_mesh(key+"-COPING",metal,"roof_coping","coping","roof",ROOF)
    m.save_mesh(key+"-UPSTANDS",base,"roof_upstand","roof_fold","roof",ROOF)


def roof_panels(m):
    for side,a,b in [("S",-15.70,.10),("N",.10,15.70)]:
        shell=Geometry()
        sloped_strip(shell,-18.87,18.87,a,b,0,.17)
        m.save_mesh(f"302-ROOF-A-{side}-DECK",shell,"roof","roof","roof",ROOF,state="photo_estimated")
    for j,side in enumerate(("S","N")):
        strips=Geometry()
        v0,v1=(-15.69,.075) if not j else (.125,15.69)
        for x in np.linspace(-18.77,18.77,117):
            sloped_strip(strips,float(x)-.013,float(x)+.013,v0,v1,.050,.075)
        m.save_mesh(f"302-ROOF-A-{side}-SEAMS",strips,"roof_seam","roof_fold","roof",ROOF,state="photo_estimated")
    ridge=Geometry()
    sloped_strip(ridge,-18.95,18.95,-.17,.10,.112,.136)
    sloped_strip(ridge,-18.95,18.95,.101,.37,.112,.136)
    m.save_mesh("302-ROOF-A-RIDGE",ridge,"roof_ridge","coping","roof",ROOF,state="photo_estimated")
    for side,s,v in [("S",-1,-15.69),("N",1,15.69)]:
        beam=Geometry()
        skin=Geometry()
        boundary=v+s*.026
        near,far=sorted((boundary-s*.027,boundary+s*.027))
        for along in [(near,far)]:
            beam.box(-18.87,18.87,*along,26.73,28.46)
        for x in np.linspace(-18.78,18.78,117):
            t=float(x)
            near,far=sorted((boundary+s*.013,boundary+s*.070))
            skin.box(t-.016,t+.016,near,far,26.777,28.473)
        beam.box(-18.90,18.90,*sorted((boundary-s*.42,boundary+s*.061)),26.70,26.752)
        m.save_mesh(f"302-ROOF-A-{side}-HAT",beam,"roof_fascia","roof","roof",ROOF,state="photo_estimated")
        m.save_mesh(f"302-ROOF-A-{side}-HAT-SEAMS",skin,"roof_fascia_seam","roof_fold","roof",ROOF,state="photo_estimated")
        rain=Geometry()
        m.bar(rain,"u",-18.85,18.85,*sorted((v-s*.135,v+s*.146)),28.342,28.417)
        m.bar(rain,"u",-18.85,18.85,*sorted((v+s*.111,v+s*.165)),28.383,28.535)
        m.bar(rain,"u",-18.85,18.85,*sorted((v-s*.149,v-s*.100)),28.382,28.496)
        m.save_mesh(f"302-ROOF-A-{side}-GUTTER",rain,"gutter","frame","roof",ROOF,state="photo_estimated")
        pipes=Geometry()
        bends=Geometry()
        for u in (-18.17,18.17):
            hidden=v+s*.065
            x=u+math.copysign(.39,u)
            pipes.tube((x,hidden,16.19),(x,hidden,27.66),.058,14)
            bend=[(x,hidden,27.60),(x,hidden,28.10),(u,hidden,28.34),(u,v+s*.105,28.37)]
            for a,b in zip(bend,bend[1:]):
                bends.tube(a,b,.063,12)
            for z in (17.42,20.48,23.45,25.97):
                bends.tube((x,hidden,z),(x,v-s*.255,z),.027,8)
        m.save_mesh(f"302-ROOF-A-{side}-DOWNSPOUTS",pipes,"downpipe","frame","outer",ROOF)
        m.save_mesh(f"302-ROOF-A-{side}-FITTINGS",bends,"rainwater_fittings","steel","outer",ROOF)
    # Gable edges follow the ridge. They connect fascia, panel cut edges and the masonry returns.
    ends=Geometry()
    hems=Geometry()
    for sign in (-1,1):
        x=sign*18.86
        a,b=sorted((x-sign*.105,x+sign*.064))
        profile=[(-15.70,26.79),(15.70,26.79),(15.70,28.455),(.1,29.52),(-15.70,28.46)]
        ends.wall_prism("v",a,b,profile)
        for v0,v1 in [(-15.7,.1),(.1,15.7)]:
            hems.tube((x,v0,roof_z(v0)+.028),(x,v1,roof_z(v1)+.028),.062,12)
    m.save_mesh("302-ROOF-A-GABLE-CLOSEOUT",ends,"roof_fascia","roof","roof",ROOF,state="photo_estimated")
    m.save_mesh("302-ROOF-A-GABLE-FOLDS",hems,"roof_edge","roof_fold","roof",ROOF,state="photo_estimated")
    m.control("302-ROOF-A-S-DECK",4)
    for side,s,z in [("E",1,25.49),("W",-1,25.56)]:
        a,b=sorted((s*18.17,s*30.30))
        key=f"302-ROOF-{side}-WING"
        m.box(key+"-DECK",(a,b,-15.58,15.58,z-.215,z),"roof","roof","roof",ROOF,state="photo_estimated")
        parapet(m,key,a,b,-15.58,15.58,z,skip_axis="W" if s>0 else "E")
        patches=Geometry()
        for x,y,dx,dy in ([(28.13,-12.5,2.58,3.22),(27.97,1.5,3.44,4.82),(28.56,12.36,2.5,3.22)] if s>0
                           else [(-28.84,12.78,1.90,3.24),(-28.75,-12.24,1.72,2.7)]):
            patches.box(x-dx/2,x+dx/2,y-dy/2,y+dy/2,z-.01,z+.078)
        m.save_mesh(key+"-LOCAL-PATCHES",patches,"roof_patch","coping","roof",ROOF)
        access=Geometry()
        x=s*28.1
        v=-8.40 if s>0 else -10.98
        access.box(x-.74,x+.74,v-.57,v+.57,z-.06,z+.42)
        access.box(x-.79,x+.79,v-.625,v+.625,z+.383,z+.473)
        for y in (13.77,-13.17):
            u=s*28.74
            access.tube((u,y,z+.001),(u,y,z+.227),.115,18)
        m.save_mesh(key+"-ACCESS-DRAINS",access,"roof_fittings","roof_fold","roof",ROOF)
    annex=Geometry()
    outline=m.design["volume_roofs"]["north"]["polygon_uv_m"]
    annex.slab(outline,20.027,20.23)
    m.save_mesh("302-ROOF-B-DECK",annex,"roof","roof","roof",ROOF,state="inferred")
    edge=Geometry()
    parap=Geometry()
    for (a,b),(c,d) in zip(outline,outline[1:]):
        edge.tube((a,b,20.506),(c,d,20.506),.092,8)
        if abs(a-c)>.02:
            parap.box(min(a,c),max(a,c),b-.085,b+.085,20.188,20.51)
        else:
            parap.box(a-.085,a+.085,min(b,d),max(b,d),20.188,20.51)
    m.save_mesh("302-ROOF-B-PARAPET",parap,"roof_parapet","wall","roof",NORTH)
    m.save_mesh("302-ROOF-B-COPING",edge,"roof_coping","roof_fold","roof",NORTH)


def frame(m):
    ucoords=list(np.linspace(-17.95,17.95,13))
    vcoords=list(np.linspace(-14.85,14.85,13))
    top,low,braces,bearings=Geometry(),Geometry(),Geometry(),Geometry()
    nodes,bolts,brackets,lights,lighting_support=Geometry(),Geometry(),Geometry(),Geometry(),Geometry()
    lower_z=26.02
    upper=lambda v:roof_z(v)-.55
    for i,u in enumerate(ucoords):
        for j,v in enumerate(vcoords):
            point=(u,v,lower_z)
            if i+1<len(ucoords):
                low.tube(point,(ucoords[i+1],v,lower_z),.061)
            if j+1<len(vcoords):
                low.tube(point,(u,vcoords[j+1],lower_z),.061)
            nodes.ball(point,.104,10,5)
    for i,(x,u) in enumerate(zip(ucoords,ucoords[1:])):
        for j,(y,v) in enumerate(zip(vcoords,vcoords[1:])):
            a,b=(x+u)*.5,(y+v)*.5
            point=(a,b,upper(b))
            for q in [(x,y,lower_z),(x,v,lower_z),(u,y,lower_z),(u,v,lower_z)]:
                braces.tube(point,q,.047,9)
            if i+2<len(ucoords):
                c=(u+ucoords[i+2])*.5
                top.tube(point,(c,b,upper(b)),.058)
            if j+2<len(vcoords):
                d=(v+vcoords[j+2])*.5
                top.tube(point,(a,d,upper(d)),.058)
            nodes.ball(point,.084,10,5)
            if i%2==0 and j%2==0:
                top.tube(point,(a,b,roof_z(b)-.10),.042,8)
    for u in ucoords[::2]:
        for s in (-1,1):
            v=s*14.93
            bearings.box(float(u)-.34,float(u)+.34,v-.278,v+.278,25.59,25.928)
            bearings.box(float(u)-.19,float(u)+.19,v-.206,v+.206,25.906,26.044)
            for x in (-.235,.235):
                bolts.tube((u+x,v,25.90),(u+x,v,26.042),.032,8)
    for u in (-12.,-6.,0.,6.,12.):
        for v in (-10.5,-3.5,3.5,10.5):
            lighting_support.tube((u,v,25.015),(u,v,26.06),.026,8)
            brackets.tube((u,v,24.97),(u,v,25.165),.189,14)
            lights.tube((u,v,24.925),(u,v,24.985),.145,18)
            brackets.box(u-.25,u+.25,v-.078,v+.078,25.068,25.157)
    for suffix,shape,role,mat,layer in [
        ("UPPER",top,"space_truss","steel","roof"),("LOWER",low,"space_truss","steel","roof"),
        ("DIAGONALS",braces,"space_truss","steel","roof"),("NODES",nodes,"truss_joint","frame","roof"),
        ("BEARINGS",bearings,"truss_bearing","stone","roof"),("FASTENERS",bolts,"truss_fastener","steel","roof"),
        ("LIGHT-CASINGS",brackets,"light_fixture","steel","hall_high"),("LIGHT-LENSES",lights,"light_fixture","light","hall_high"),
        ("LIGHT-DROPS",lighting_support,"equipment_support","steel","hall_high")]:
        m.save_mesh(f"302-A-TRUSS-{suffix}",shape,role,mat,layer,ROOF,state="photo_estimated",room="L1-HALL")


def build_envelope(m,site):
    build_walls(m,site)
    roof_panels(m)
    frame(m)

