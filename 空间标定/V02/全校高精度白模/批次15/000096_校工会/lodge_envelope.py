"""Editable envelope derived from McCormick Lodge No. 2 photographs."""
import math

from metric_geometry import Face, MeshBuffer, Port

HISTORIC = "UN280-ARCHIVE"
BRACKET = "UN280-EAVE-2018"


def emit(builder, key, buffer, role, level="", source=HISTORIC, obstacle=False):
    return builder.emit(key, key, buffer, role, (source,), "observed_tier_display_dims_inferred",
                        level, "obstacle" if obstacle else None)


def aperture(face, level_z, center, width, sill, spring, rise=0.0):
    offset = face.length * center
    return Port(offset - width/2, offset + width/2, level_z+sill, level_z+spring, rise)


def glazed_arch(face, opening):
    left, right = opening.left, opening.right
    mid = (left + right) / 2
    z, top, rise = opening.bottom, opening.head, opening.rise
    out = MeshBuffer()
    for a in (left+.025, right-.074, mid-.025):
        face.band(out, a, a+.049, z+.021, top-.008, .085,.154,"frame")
    for h in (z+.025,top-.058,z+(top-z)*.73):
        face.band(out,left+.023,right-.023,h,h+.04,.084,.154,"frame")
    border = [(left+.073,z+.073),(right-.073,z+.073),(right-.073,top-.03)]
    if rise:
        radius = (right-left)/2-.072
        border.extend((mid+radius*math.cos(k*math.pi/20),
                       top+(rise-.027)*math.sin(k*math.pi/20)-.02) for k in range(1,20))
        face.fan(out,mid,top,(right-left)/2,rise,.104,13,"brick",depth=-.027)
        face.line(out,[(mid+((right-left)/2-.046)*math.cos(i*math.pi/20),
                        top+(rise-.038)*math.sin(i*math.pi/20)) for i in range(21)],
                  .024,"frame",d=.095,n=7)
    border.append((left+.073,top-.03))
    face.prism(out,border,.117,.135,"glass")
    face.band(out,left-.125,right+.125,z-.133,z-.057,-.151,.045,"stone")
    face.band(out,left-.081,right+.081,z-.056,z+.006,-.177,.039,"stone_light")
    return out


def front_door(face, opening):
    left,right,z,head=opening.left,opening.right,opening.bottom,opening.head
    sash=MeshBuffer()
    for x in (left+.024,right-.077):
        side=1 if x<face.length/2 else 0
        face.band(sash,x,x+.055,z,head,.053,.202,"frame")
        face.band(sash,x,x+.052,z+.035,head-.12,.19,1.12,"frame")
        face.band(sash,x,x+.053,z+.23,z+1.88,.34,.98,"glass")
        face.band(sash,x,x+.063,z+.95,z+1.004,.82 if side else .73,.91,"iron")
    face.band(sash,left,right,head-.11,head-.005,.05,.209,"frame")
    face.band(sash,left-.108,left+.002,z,head+.095,-.065,.068,"stone")
    face.band(sash,right-.002,right+.108,z,head+.095,-.065,.068,"stone")
    face.band(sash,left-.12,right+.12,head+.002,head+.105,-.081,.084,"stone_light")
    return sash


def walls(builder,L,W,z,step,level):
    sections = [("S",Face((0,0),(L,0))),("E",Face((L,0),(L,W))),
                ("N",Face((L,W),(0,W))),("W",Face((0,W),(0,0)))]
    for side, face in sections:
        if side in {"S","N"}:
            bays = ((.126,1.46,0.),(.340,1.00,.21),(.502,1.28,.17),
                    (.665,1.00,.21),(.864,1.46,0.))
        else:
            bays = ((.21,1.29,.05),(.52,1.14,.19),(.80,1.29,.05))
        windows=[]
        for x,width,rise in bays:
            if level=="L1" and side=="N" and x==.502:
                continue
            windows.append(aperture(face,z,x,width,.78 if rise else .61,2.36 if rise else 2.64,rise))
        door=aperture(face,z,.5,1.98,0,2.47) if side=="N" and level=="L1" else None
        all_openings = windows + ([door] if door else [])
        stem = f"{level}-{side}"
        emit(builder,stem+"-masonry-wall",face.wall(z, z+step,.31,all_openings,masonry=True),"wall",
             level,obstacle=True)
        for i,window in enumerate(windows,1):
            emit(builder,f"{stem}-arched-or-tall-casement-{i}",glazed_arch(face,window),"window",level,obstacle=True)
        if door:
            emit(builder,stem+"-recessed-double-door",front_door(face,door),"door",level,obstacle=True)
        trim=MeshBuffer()
        face.band(trim,.10,face.length-.10,z+step-.19,z+step-.139,-.056,.011,"brick")
        emit(builder,stem+"-corner-quoin-and-joint",trim,"facade_trim",level)
    for name,x,y,sx,sy in (("sw",0,0,1,1),("se",L,0,-1,1),("ne",L,W,-1,-1),("nw",0,W,1,-1)):
        corner=MeshBuffer()
        for i in range(math.floor(step/.071)):
            dx,dy=(.25,.112) if i%2 else (.112,.25)
            ear=.018
            corners=[(-ear,-ear),(dx,-ear),(dx,.035),(.035,.035),(.035,dy),(-ear,dy)]
            ring=[(x+sx*u,y+sy*v) for u,v in corners]
            low=z+i*.071+.004
            corner.prism(ring,low,low+.063,"brick" if i%11 else "alt")
        emit(builder,f"{level}-{name}-alternating-corner-brick-bond",corner,"facade_trim",level)


def foundation(builder,L,W,first,ground):
    vent_z=ground+.065
    for side,a,c in (("N",(L,W),(0,W)),("S",(0,0),(L,0)),
                     ("W",(0,W),(0,0)),("E",(L,0),(L,W))):
        f=Face(a,c)
        vents=[aperture(f,vent_z,x,.68,.06,.38,.098) for x in (.32,.68)]
        q=f.wall(ground-.26,first,.31,vents)
        f.band(q,.025,f.length-.025,first-.11,first-.016,-.086,.004,"stone")
        for v in vents:
            trim=glazed_arch(f,v)
            q.merge(trim,lambda x,y,z:(x,y,z))
        emit(builder,f"raised-plinth-{side}-and-low-lights",q,"foundation","L1")


def lower_cornice(builder,face,key,start,end,wall_z,depth):
    span=end-start
    mesh=MeshBuffer()
    def point(u,v):
        lift=.072*(abs(u-.5)*2)**4
        return face.p(start+u*span,wall_z+.27*(1-v)+lift,-.024-depth*v)
    runs=max(4,int(math.ceil(span/.155)))
    rows=5
    pts=[point(i/runs,j/rows) for j in range(rows+1) for i in range(runs+1)]
    faces=[(j*(runs+1)+i,j*(runs+1)+i+1,(j+1)*(runs+1)+i+1,(j+1)*(runs+1)+i)
           for j in range(rows) for i in range(runs)]
    mesh.add(pts,faces,"roof")
    for i in range(1,runs):
        course = [point(i/runs,t/rows) for t in range(rows+1)]
        mesh.tube([(a,b,z+.017) for a,b,z in course],.046,"tile",8)
    for a,b,h0,h1 in ((-.091,.014,-.12,-.04),(-.105,-.033,-.054,.011),(-.121,-.072,-.01,.038)):
        face.band(mesh,start,end,wall_z+h0,wall_z+h1,-depth+a,-depth+b,"post" if h0<-.1 else "ridge")
    for j in range(6):
        inner=-depth+.021+j*depth/6
        face.band(mesh,start+.009,end-.009,wall_z-.118,wall_z-.092,inner,
                  inner+depth/6-.006,"post")
    emit(builder,key+"-tile-and-fascia",mesh,"canopy","L1",obstacle=True)
    inserted_brackets(builder,face,key,start+.10,end-.10,wall_z-.116,depth,"L1")


def inserted_brackets(builder,face,key,start,end,top,projection,level):
    count=max(1,math.ceil((end-start)/.78))
    width=.14
    mesh=MeshBuffer()
    for i in range(count):
        sx=start+(end-start)*(i+.5)/count
        for row,reach in enumerate((.99,.77,.55,.34)):
            z=top-.16*(row+1)
            face.band(mesh,sx-width/2,sx+width/2,z,z+.136,-projection*reach,.11,"post")
            face.band(mesh,sx-width*.81,sx+width*.81,z+.135,z+.164,
                      -projection*reach*.88,-projection*reach*.88+.12,"post")
    emit(builder,key+"-straight-stepped-inserted-brackets",mesh,"eave_bracket",level,BRACKET)


def entrance(builder,L,W,first,step):
    f=Face((L,W),(0,W))
    center=L*.50
    roof=first+2.92
    lower_cornice(builder,f,"north-central-porch",center-2.06,center+2.06,roof,1.59)
    for j,s in enumerate((center-1.57,center+1.57),1):
        q=MeshBuffer()
        for reach,z0,z1 in ((.29,0,.10),(.24,.10,.23),(.17,.23,2.43),(.21,2.43,2.57),(.25,2.57,2.74)):
            f.band(q,s-reach,s+reach,first+z0,first+z1,-1.38-reach,-1.38+reach,
                   "stone" if reach>.21 and z0<.24 else "brick")
        emit(builder,f"north-porch-square-pier-{j}",q,"column","L1",obstacle=True)
    for tag,f0,s,e in (("north-wing-left",f,.045,L*.265),("north-wing-right",f,L*.744,L-.046),
                          ("west-return",Face((0,W),(0,0)),.045,W-.05),
                          ("east-return",Face((L,0),(L,W)),.05,W-.046)):
        lower_cornice(builder,f0,tag,s,e,first+step-.28,.81)
    corner_fascia(builder,L,W,first+step-.28)


def corner_fascia(builder,L,W,z):
    """Close the two lower roof returns by woven tiles and an exposed diagonal ridge."""
    for label,wall_x,sign in (("nw",0,-1),("ne",L,1)):
        patch=MeshBuffer()
        depth=.834
        x=wall_x+depth*sign
        end=W+depth
        root=(wall_x,W,z+.342)
        outer=(x,end,z+.072)
        quad=(root,(x,W-.055,z+.069),outer,(wall_x-sign*.053,end,z+.069))
        patch.add(quad,[(0,1,2),(0,2,3)] if sign<0 else [(0,2,1),(0,3,2)],"roof")
        for i in range(1,6):
            d=i*.144
            joint=(wall_x+sign*d,W+d,z+.342-(.270*d/depth)+.025)
            patch.tube([joint,(wall_x+sign*d,end,z+.090)],.043,"tile",8)
            patch.tube([joint,(x,W+d,z+.090)],.043,"tile",8)
        patch.tube([root,outer],.066,"ridge",9)
        patch.box(min(x,wall_x),max(x,wall_x),end-.045,end+.045,z-.079,z+.044,"post")
        patch.box(x-.043,x+.043,W,end,z-.079,z+.044,"post")
        emit(builder,f"lower-roof-{label}-tiled-hip-and-returns",patch,"eave","L1")


def main_roof(builder,L,W,first,step):
    eaves=first+step*2
    half=W/2
    projection=.98
    skirt=[(-1.22,-projection),(L+1.22,-projection),(L+1.22,W+projection),(-1.22,W+projection)]
    shoulder=[(2.92,half-1.73),(L-2.92,half-1.73),(L-2.92,half+1.73),(2.92,half+1.73)]
    ridge=[(2.92,half-.045),(L-2.92,half-.045),(L-2.92,half+.045),(2.92,half+.045)]
    levels=(skirt,shoulder,ridge)
    elevations=(eaves,eaves+1.79,eaves+2.72)
    roof=MeshBuffer()
    tiles=MeshBuffer()
    samples=10
    for k in range(4):
        i=(k+1)%4
        def row_point(row,u):
            a,c=levels[row][k],levels[row][i]
            lift=.26*(abs(u-.5)*2)**5 if row==0 else 0.
            return (a[0]+u*(c[0]-a[0]),a[1]+u*(c[1]-a[1]),elevations[row]+lift)
        def point(u,v):
            if v <= .7:
                a,c,t=row_point(0,u),row_point(1,u),v/.7
            else:
                a,c,t=row_point(1,u),row_point(2,u),(v-.7)/.3
            curve=.054*math.sin(t*math.pi) if v<=.7 else .035*math.sin(t*math.pi)
            return (a[0]+t*(c[0]-a[0]),a[1]+t*(c[1]-a[1]),a[2]+t*(c[2]-a[2])-curve)
        n=math.ceil(math.dist(skirt[k],skirt[i])/.157)
        cuts=[j*.1 for j in range(samples+1)]
        end=7 if k%2 else samples
        pts=[point(j/n,cuts[row]) for row in range(end+1) for j in range(n+1)]
        faces=[(row*(n+1)+j,row*(n+1)+j+1,(row+1)*(n+1)+j+1,(row+1)*(n+1)+j)
               for row in range(end) for j in range(n)]
        roof.add(pts,faces,"roof")
        if k%2:
            roof.add([row_point(1,0),row_point(1,1),row_point(2,1),row_point(2,0)],[(0,1,2,3)],"brick")
        for n0 in range(1,n):
            course=[point(n0/n,cuts[x]) for x in range(end+1)]
            tiles.tube([(a,b,z+.023) for a,b,z in course],.046,"tile",8)
            tiles.tube([(course[0][0],course[0][1],course[0][2]-.023),
                        (course[1][0],course[1][1],course[1][2]-.025)],.057,"ridge",8)
        tiles.tube([tuple(v+(0.075 if j==2 else 0) for j,v in enumerate(point(0,s))) for s in cuts[:end+1]],
                   .09,"ridge",11)
    roof.box(0,L,0,W,eaves-.148,eaves-.011,"lining")
    emit(builder,"historic-double-eaves-hip-and-gable-roof",roof,"roof")
    for side,f,d in (("N",Face((L,W),(0,W)),projection),("S",Face((0,0),(L,0)),projection),
                     ("E",Face((L,0),(L,W)),1.22),("W",Face((0,W),(0,0)),1.22)):
        soffit=MeshBuffer()
        for j in range(6):
            face_lo=-d+.019+j*d/6
            f.band(soffit,.026,f.length-.024,eaves-.15,eaves-.119,face_lo,
                   face_lo+d/6-.005,"post")
        emit(builder,f"{side}-upper-eaves-board-and-edge",soffit,"eave","L2",BRACKET)
        inserted_brackets(builder,f,f"{side}-upper-eaves",.15,f.length-.15,eaves-.149,d,"L2")
    hi=eaves+2.72
    tiles.box(2.78,L-2.78,half-.15,half+.15,hi-.02,hi+.14,"ridge")
    for x in (2.94,L-2.94):
        tiles.box(x-.16,x+.16,half-.145,half+.145,hi+.07,hi+.77,"brick")
        tiles.box(x-.20,x+.20,half-.185,half+.185,hi+.72,hi+.82,"ridge")
        tiles.tube([(x,half,hi+.82),(x,half,hi+.865)],.123,"ridge",10)
    emit(builder,"historic-tile-courses-capped-ridge-and-paired-uprights",tiles,"roof_tile")
