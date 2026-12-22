"""Wall openings, recessed guest balconies, lake entrance and articulated north end."""

from math import dist

import bpy

from metric_geometry import Face, MeshBuffer, Port
from plan_049 import BAY_EDGES, CROWN, ENTRY, LEVELS, RECESS, ROOF, SOURCES, label, north_bow, shell, west


def emit(b,key,q,role,source,n=None,walk=None,state="photo_estimated"):
    if q.faces:
        return b.emit(key,key,q,role,(SOURCES.get(source,source),),state,
                      label(n) if n is not None else "",walk)


def grids(face, q, bounds, panes, inset, rows=2, glass="glass"):
    a,c,z,h=bounds
    lip=.044
    col=[a+(c-a)*j/panes for j in range(panes+1)]
    heights=[z+(h-z)*j/rows for j in range(rows+1)]
    for j,level in enumerate(heights):
        face.band(q,a,c,level-lip/2,level+lip/2,inset-.045,inset+.065,"frame")
    for i,p in enumerate(col):
        face.band(q,p-lip/2,p+lip/2,z+lip*.5,h-lip*.5,inset-.04,inset+.068,"metal" if i in (0,len(col)-1) else "frame")
    for p,r in zip(col,col[1:]):
        for lower,upper in zip(heights,heights[1:]):
            face.band(q,p+.024,r-.024,lower+.026,upper-.026,inset+.012,inset+.034,glass)


def podium(b):
    low=LEVELS[1]
    roof=LEVELS[4]
    outline=shell(1)
    for index,(a,c) in enumerate(zip(outline,outline[1:]+outline[:1])):
        face=Face(a,c)
        ports=[]
        if index==1:
            for v in (1.45,9.3,17.4,25.25,33.12,41.05,48.92,82.35,89.45,96.69):
                for a0 in (v,v+2.16,v+4.27):
                    ports.append(Port(a0,a0+1.45,low+.83,LEVELS[2]-.31))
                    ports.append(Port(a0,a0+1.52,LEVELS[2]+.34,LEVELS[3]-.34))
            for v,w in ((2.3,13.1),(16.9,13.62),(33.7,14.5),(85.48,8.95),(97.05,9.87)):
                ports.append(Port(v,v+w,LEVELS[3]+.25,roof-.56))
            center=ENTRY-a[1]
            ports.extend((Port(center-5.43,center+5.42,low,12.10),
                          Port(center-9.20,center-6.12,7.46,12.10),
                          Port(center+6.13,center+9.18,7.46,12.10),
                          Port(center-10.0,center+9.83,13.72,18.54)))
        elif index==9:
            for x in tuple(range(7,106,6)):
                for n in range(1,4):
                    ports.append(Port(x,x+(3.35 if n>1 else 2.85),LEVELS[n]+.88,LEVELS[n+1]-.73))
            ports.append(Port(14,16.60,low,low+2.68))
        else:
            count=max(1,round(face.length/3.4))
            for j in range(count):
                a0=(j+.19)*face.length/count
                a1=(j+.78)*face.length/count
                for n in range(1,4):
                    ports.append(Port(a0,a1,LEVELS[n]+1.14,LEVELS[n+1]-.88))
        q=face.wall(low,roof,.42,ports,masonry=False)
        q2=MeshBuffer()
        for entry in ports:
            a0,a1,z,h=entry.left,entry.right,entry.bottom,entry.head
            is_main=index==1 and h>12 and z==low
            if is_main:
                grids(face,q2,(a0+.08,a1-.08,low+3.16,h-.055),10,.38,3,"glass_light")
                for s,t in ((a0+.07,a0+2.5),(a1-2.5,a1-.07)):
                    grids(face,q2,(s,t,low+.06,low+3.12),2,.39,1,"glass_light")
            else:
                if z!=low:
                    grids(face,q2,(a0+.036,a1-.036,z+.04,h-.036),max(1,round((a1-a0)/.88)),.375,2)
            if z>low+.2:
                face.band(q2,a0-.045,a1+.045,z-.072,z+.003,-.127,.38,"stone_light")
        for n in range(1,4):
            z=LEVELS[n]
            face.band(q2,.12,face.length-.12,z-.018,z+.122,-.052,-.011,"stone" if n==1 else "brick")
        if index==1:
            for port in ports:
                if port.right-port.left<2.0:
                    face.band(q2,port.left-.11,port.left-.006,port.bottom-.05,port.head+.08,-.289,.012,"brick")
                    face.band(q2,port.right+.006,port.right+.11,port.bottom-.05,port.head+.08,-.289,.012,"brick")
                    face.band(q2,port.left-.103,port.right+.105,port.head+.02,port.head+.19,-.282,.014,"brick")
            face.band(q2,0,face.length,LEVELS[3]-.245,LEVELS[3]+.19,-.26,-.014,"brick")
        if index in (0,1,8,9):
            face.band(q2,.01,face.length-.01,low-.26,low-.03,-.16,.03,"stone_light")
            for z in (roof-.23,roof-.15):
                face.band(q2,0,face.length,z,z+.033,-.076,-.017,"stone_light")
        emit(b,f"podium-{index:02d}-opening-wall",q,"wall","shell" if index==1 else "pending",walk="obstacle",
             state="photo_estimated" if index==1 else "inferred")
        emit(b,f"podium-{index:02d}-glass-and-sills",q2,"window","shell" if index in (1,4,5,6) else "pending",
             walk="obstacle")
    gate(b)


def gate(b):
    q=MeshBuffer()
    fw=Face((20.958,ENTRY-12),(20.958,ENTRY+12))
    # Masonry shows a staggered brick well, a full surround and deeply recessed storefront.
    for lo,hi in ((3.02,4.14),(19.85,20.93),(22.28,23.62)):
        for z0,z1,grade in ((LEVELS[1]-.16,LEVELS[1]+.26,"stone"),
                            (LEVELS[1]+.26,12.8,"brick")):
            fw.band(q,lo,hi,z0,z1,-.51,-.002,grade)
    fw.band(q,3.02,20.92,12.80,13.49,-.52,-.002,"brick")
    fw.band(q,6.27,17.56,9.15,9.87,-.42,-.009,"brick")
    portal_bounds=(6.53,17.45,LEVELS[1],12.1)
    fw.band(q,6.23,17.71,7.53,7.80,-.68,-.003,"metal")
    canopy=MeshBuffer()
    canopy.box(20.83,25.73,ENTRY-6.18,ENTRY+6.18,7.57,7.84,"glass_light")
    for i in range(12):
        y=ENTRY-5.91+i*1.077
        canopy.box(20.93,25.54,y-.062,y+.062,7.41,7.57,"frame")
    for x in (21.13,22.38,23.89,25.45):
        canopy.box(x-.039,x+.039,ENTRY-6.14,ENTRY+6.14,7.48,7.57,"frame")
    for x in (21.58,23.22,24.88):
        for y in (ENTRY-4.76,ENTRY+4.76):
            canopy.circle(x,y,7.37,7.46,.13,"light",18)
    frame=MeshBuffer()
    opening_y=(ENTRY-1.58,ENTRY+1.58)
    for y in (opening_y[0],opening_y[1]):
        frame.box(20.19,20.52,y-.065,y+.065,LEVELS[1],7.53,"frame")
    frame.box(20.19,20.57,opening_y[0],opening_y[1],7.17,7.33,"metal")
    for y,sign in ((ENTRY-1.53,-1),(ENTRY+1.53,1)):
        frame.box(19.25,20.78,y-.075,y+.075,LEVELS[1]+.03,7.14,"frame")
        frame.box(19.30,20.70,y+sign*.077-.021,y+sign*.077+.021,LEVELS[1]+.27,6.95,"glass_light")
        frame.tube([(20.23,y-sign*.17,5.10),(20.23,y-sign*.17,5.66)],.034,"metal")
    for start,end in ((ENTRY-5.34,ENTRY-1.62),(ENTRY+1.62,ENTRY+5.30)):
        f=Face((20.46,start),(20.46,end))
        grids(f,frame,(0,end-start,LEVELS[1]+.02,7.17),3,.02,2,"glass_light")
    # Close-scale brick returns and drip channels, limited to the photographed entrance.
    fw.bricks(q,LEVELS[1]+.26,13.24,[Port(portal_bounds[0]-.10,portal_bounds[1]+.1,LEVELS[1]-.1,13.6)],
              depth_low=-.018,depth_high=-.006,brick_h=.076,brick_w=.235)
    for lo,hi in ((2.1,5.3),(18.4,22.3)):
        for z in (4.22,4.42,7.08,9.16,12.61):
            fw.band(q,lo,hi,z,z+.045,-.051,-.019,"joint")
    emit(b,"east-entrance-solid-brick-returns",q,"portal","entry")
    emit(b,"east-entrance-grid-canopy",canopy,"canopy","entry")
    emit(b,"two-open-glass-doors",frame,"door","entry",1,"obstacle")
    sign=MeshBuffer()
    ring=[(20.70,ENTRY+7.78,9.28),(21.07,ENTRY+7.78,9.28)]
    sign.tube(ring,[.99,.99],"stone_light",64)
    sign.tube([(21.08,ENTRY+7.78,9.28),(21.127,ENTRY+7.78,9.28)],.77,"stone_dark",56)
    sign.box(20.88,21.08,ENTRY+5.87,ENTRY+9.69,7.81,8.03,"metal")
    emit(b,"east-entry-signet-and-inscription-base",sign,"sign","entry")
    model_letters(b,"east-entry-hotel-lettering","中大学人馆",21.121,ENTRY+7.76,8.15,.70)
    model_letters(b,"east-entry-english-identification","SYSU Hotel & Conference Centre",21.125,ENTRY+7.77,7.55,.23)



def model_letters(b,key,caption,x,y,z,size):
    logo=bpy.data.curves.new(key,"FONT")
    logo.body=caption
    logo.font=bpy.data.fonts.load("C:/Windows/Fonts/msyh.ttc",check_existing=True)
    logo.align_x="CENTER"
    logo.size=size
    logo.extrude=.020
    logo.bevel_depth=.009
    obj=bpy.data.objects.new(key,logo)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    mesh=bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    q=MeshBuffer()
    q.add([(x+v.co.z,y+v.co.x,z+v.co.y) for v in mesh.vertices],
          [tuple(f.vertices) for f in mesh.polygons],"stone_light")
    bpy.data.objects.remove(obj,do_unlink=True)
    bpy.data.meshes.remove(mesh)
    bpy.data.curves.remove(logo)
    emit(b,key,q,"sign","entry")


def straight_upper(b,number):
    z=LEVELS[number]
    top=LEVELS.get(number+1,ROOF)
    rim=18.83 if number>=14 else 20.55
    start=4.25 if number>=14 else 3.60
    face=Face((rim,start),(rim,109.50))
    structure,glass=MeshBuffer(),MeshBuffer()
    edges=[start,*[edge for edge in BAY_EDGES if edge>start],99.11,103.79,109.50]
    bands=list(zip(edges,edges[1:]))
    if number>=14:
        bands=[(start+i*(109.50-start)/22,start+(i+1)*(109.50-start)/22) for i in range(22)]
    cut=number in (5,6,7,8)
    segments=[]
    for a,c in bands:
        if c-a<.16:
            continue
        if cut:
            segments.extend((lo,hi) for lo,hi in ((a,min(c,RECESS[0])),(max(a,RECESS[1]),c)) if hi-lo>.43)
        else:
            segments.append((a,c))
    steps={12:109.5,13:100.6,14:88.9,15:75.4}
    top_end=steps.get(number,109.50)
    spread=[]
    for a,c in segments:
        if a<top_end<c:
            spread.extend(((a,top_end),(top_end,c)))
        else:
            spread.append((a,c))
    decks=MeshBuffer()
    for j,(a,c) in enumerate(spread):
        front=(20.55 if number<14 else 20.54) if c<=top_end+.001 else (17.58 if number>=14 else 18.52)
        is_balcony=c<=top_end+.001
        face=Face((front,start),(front,109.50))
        if front>rim+.1:
            decks.box(rim-.015,front+.022,a,c,z-.226,z,"floor")
        a-=start
        c-=start
        sill=z+.47
        head=top-.62
        right=c-.24
        left=a+.21
        face.band(structure,a,c,z-.22,sill,-.20,.12,"brick")
        face.band(structure,a,c,head,top-.22,-.20,.12,"brick")
        if right-left>.84:
            face.band(structure,a,left,sill,head,-.202,.94,"brick")
            face.band(structure,right,c,sill,head,-.202,.94,"brick")
            grids(face,glass,(left+.023,right-.022,z+.093,head-.058),3,1.62 if is_balcony else .39,2)
            if is_balcony:
                grids(face,glass,(left+.012,right-.012,sill+.012,z+1.075),3,.08,1,"glass_light")
                face.band(glass,left+.012,right-.012,z+1.074,z+1.117,.003,.15,"metal")
                face.band(glass,left+.085,right-.085,sill+.02,sill+.064,.016,.157,"stone_light")
        else:
            face.band(structure,a,c,sill,head,0,.47,"brick")
        for m in range(4):
            zz=z-.087+m*.094
            face.band(structure,a+.012,c-.012,zz,zz+.015,-.207,-.2005,"joint")
    if number==4:
        face=Face((rim,start),(rim,109.50))
        for a,c in ((.58,37),(37.3,61),(61.32,92.7),(93,105.2)):
            face.band(structure,a,c,z+.005,z+.15,-.27,.89,"stone_light")
    emit(b,f"{label(number)}-stepped-balcony-deck-extension",decks,"floor","shell",number,"support")
    emit(b,f"{label(number)}-lake-wall-bays-and-brick-sills",structure,"wall","shell",number)
    emit(b,f"{label(number)}-lake-balcony-glazing-and-window-frames",glass,"window","shell",number,"obstacle")
    if cut:
        lower,upper=RECESS
        q=MeshBuffer()
        sub=Face((rim-6.14,lower),(rim-6.14,upper))
        apertures=[Port(.52,sub.length-.49,z+.37,top-.43)]
        q=sub.wall(z,top,.50,apertures)
        for a in apertures:
            grids(sub,q,(a.left+.04,a.right-.04,a.bottom+.04,a.head-.04),8,.26,1,"glass_mid")
        for v,direction in ((lower,1),(upper,-1)):
            edge=Face((rim-6.14,v),(rim+.02,v)) if direction==1 else Face((rim+.02,v),(rim-6.14,v))
            edge.band(q,.002,edge.length,z,top-.009,0,.31,"brick")
            for zz in (z+.75,z+1.4,z+2.06,z+2.71):
                edge.band(q,.018,edge.length-.01,zz,zz+.014,-.009,-.001,"joint")
        if number==8:
            q.box(rim-6.13,rim+.09,lower+.002,upper-.003,top-.59,top-.223,"stone_dark")
        for v in (lower,upper):
            q.box(rim-.25,rim+.077,v-.188,v+.187,z-.053,top-.002,"brick")
        emit(b,f"{label(number)}-deep-recess-returns-and-back-wall",q,"wall","shell",number,"obstacle")
        if number in (6,8):
            q=MeshBuffer()
            q.box(rim-6.22,rim-4.07,lower+.20,upper-.20,z-.24,z,"ivory")
            side=Face((rim-4.07,lower+.20),(rim-4.07,upper-.20))
            grids(side,q,(.08,side.length-.08,z+.07,z+1.06),12,.045,1,"glass_light")
            emit(b,f"{label(number)}-recessed-gallery-and-glass-edge",q,"floor","shell",number,"support")


def western_upper(b,number):
    z,top=LEVELS[number],LEVELS.get(number+1,ROOF)
    pts=shell(number)
    back=Face(pts[-1],pts[0])
    bays=[4.4,8.78,13.6,18.1,22.65,27.09,31.6,36.0,40.7,45.3,49.9,54.5,59.1,63.8,68.3,73.0,77.6,82.3,87.0,91.6,96.3,101.1]
    ports=[Port(a,a+2.77,z+.66,top-.78) for a in bays if a+2.77<back.length-.18]
    wall=back.wall(z,top,.26,ports)
    for p in ports:
        grids(back,wall,(p.left+.025,p.right-.025,p.bottom+.04,p.head-.037),3,.17,2)
        back.band(wall,p.left-.075,p.right+.068,p.bottom-.05,p.bottom,-.12,.17,"stone")
    back.band(wall,.025,back.length-.025,z+.13,z+.233,-.063,-.007,"stone_light")
    emit(b,f"{label(number)}-west-individual-window-reveals",wall,"wall","pending",number,"obstacle","inferred")
    end=Face(pts[0],pts[1])
    windows=[Port(c,c+2.93,z+.53,top-.64) for c in (1.95,7.24,12.9,17.5) if c+2.93<end.length-.22]
    wall=end.wall(z,top,.28,windows)
    for p in windows:
        grids(end,wall,(p.left+.03,p.right-.03,p.bottom+.03,p.head-.03),3,.19,2)
    for j in range(3):
        end.band(wall,.02,end.length-.02,z+.21+j*.11,z+.234+j*.11,-.065,-.001,"joint")
    emit(b,f"{label(number)}-south-return-and-window-heads",wall,"wall","pending",number,"obstacle","inferred")


def north_upper(b,n):
    z,top=LEVELS[n],LEVELS.get(n+1,ROOF)
    bow=north_bow(base=109.5)
    inner=north_bow(base=109.5,rx=(8.5 if n<13 else 10.25),ry=(5.73 if n<13 else 7.28))
    q=MeshBuffer()
    for j,(a,c) in enumerate(zip(inner,inner[1:])):
        face=Face(a,c)
        face.band(q,.005,face.length-.003,z+.106,top-.41,.057,.120,"glass_light")
        face.band(q,0,.051,z+.092,top-.38,.024,.143,"frame")
        for zz in (z+.13,z+1.42,top-.48):
            face.band(q,.02,face.length-.016,zz,zz+.029,.012,.151,"metal")
    emit(b,f"{label(n)}-north-curved-room-glazing",q,"window","north",n,"obstacle")
    curb=MeshBuffer()
    for a,c in zip(bow,bow[1:]):
        face=Face(a,c)
        face.band(curb,0,face.length,z-.23,z+.25,.008,.37,"brick")
        if n<13:
            face.band(curb,.014,face.length-.004,z+.275,z+1.095,.02,.078,"glass_light")
            face.band(curb,0,.045,z+.25,z+1.13,-.005,.11,"metal")
            face.band(curb,0,face.length,z+1.083,z+1.127,-.004,.11,"metal")
    for a,c in (((20.54,109.50),bow[0]),(bow[-1],(west(109.5),109.50))):
        q=MeshBuffer()
        f=Face(a,c)
        f.band(curb,0,f.length,z,top,0,.24,"brick" if n>=13 else "panelling")
        for zz in (z+.28,z+.77,z+1.25):
            f.band(curb,.023,f.length-.022,zz,zz+.022,-.059,-.001,"joint")
    emit(b,f"{label(n)}-north-curved-balcony-fascia-and-rail",curb,"guardrail","north",n,"obstacle")


def roofing(b):
    q=MeshBuffer()
    q.box(18.45,21.70,106.40,109.63,LEVELS[5],CROWN,"brick")
    q.box(15.37,21.86,96.25,102.85,CROWN-.63,CROWN,"brick")
    north_curve=north_bow(109.45,12.8,9.1,1.68)
    cap=[(-19.48,103.71),(21.82,103.71),(21.82,109.45),*north_curve,(-18.17,109.45)]
    q.prism(cap,CROWN-.92,CROWN,"brick")
    overhead=Face((18.825,15.1),(18.825,104.40))
    overhead.band(q,0,overhead.length,CROWN-.38,CROWN, -.34,2.35,"brick")
    overhead.band(q,0,overhead.length,ROOF+.22,ROOF+.37,-.20,.42,"stone_light")
    overhead.band(q,0,overhead.length,ROOF-.50,ROOF+.12,-.34,.22,"brick")
    for j in range(22):
        p=j*overhead.length/22
        w=overhead.length/22
        for zz in range(29):
            z=ROOF+.24+.104*zz
            overhead.band(q,p+.11,p+w-.105,z,z+.067,-.10,.043,"frame")
        overhead.band(q,p,p+.094,ROOF+.235,CROWN-.37,-.12,.14,"stone_light")
    emit(b,"north-crown-and-screened-long-mechanical-windows",q,"roof_detail","north")
    lid=MeshBuffer()
    shell15=shell(15)
    for a,c in zip(shell15,shell15[1:]+shell15[:1]):
        face=Face(a,c)
        face.band(lid,.009,face.length-.01,ROOF,ROOF+.33,.0,.26,"roof")
        face.band(lid,.012,face.length-.012,ROOF+.33,ROOF+.393,-.027,.279,"stone_light")
    for k,v in enumerate((15.7,36.9,47.55,73.1,87.42)):
        origin=west(v)+4.25+(.88 if k%2 else 0)
        lid.box(origin,origin+4.76,v-2.11,v+2.13,ROOF,ROOF+(1.4 if k%2 else 2.05),"lining")
        lid.box(origin-.055,origin+4.818,v-2.171,v+2.192,ROOF+(1.4 if k%2 else 2.05),ROOF+(1.60 if k%2 else 2.25),"roof")
        for j in range(7):
            lid.box(origin+.43+j*.58,origin+.79+j*.58,v-2.165,v-2.117,ROOF+.34,ROOF+1.05,"frame")
        for j in range(3):
            x=origin+5.69+j*1.51
            lid.box(x,x+1.11,v-.34,v+1.31,ROOF,ROOF+.77,"metal")
            lid.circle(x+.51,v+.46,ROOF+.77,ROOF+.818,.393,"frame",20)
    emit(b,"roof-stepped-parapet-and-service-plant",lid,"roof_equipment","roof")


def generate(b):
    podium(b)
    for n in range(4,16):
        straight_upper(b,n)
        western_upper(b,n)
        north_upper(b,n)
    roofing(b)

