"""Physical access, cores and terrain for the 628 A block."""
import gzip
import json
import math
from pathlib import Path

from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import delaunay_2d_cdt

from mesh_parts import Batch, doorway, open_wall, in_polygon

WEST=(2.43,7.59)
EAST=(48.25,53.41)
ENTRY_Y=13.06
RUN_START=21.31
TURN_Y=24.45
TURN_BACK=25.54
LEVEL_LOBBY=20.29
ELEVATORS=((2.75,4.76,16.19,19.10),(4.90,7.16,16.19,19.10),(49.28,51.62,16.93,19.62))
STAIR_CUTS=((2.47,7.55,RUN_START,25.62),(48.29,53.37,RUN_START,25.62))
RAMP_CUT=(-.15,11.64,3.69,8.18)
METRO_CUT=(10.78,16.88,-1.23,4.49)

# Extent of the local surface; the north edge ends short of the campus road.
OUTER=[(-9.4,-4.7),(4.8,-4.45),(18,-4.12),(35,-3.98),(51,-2.65),(65.8,-2.05),
       (69.0,1.0),(69.0,12.8),(68.2,24.6),(66.2,28.18),(55.0,28.58),
       (39.4,27.95),(23.85,27.85),(5.6,27.31),(-1.18,26.15),(-8.2,22.1),(-11.0,15.5),(-11.09,11.0)]


class Terrain:
    def __init__(self,project,path):
        self.project=project
        data=json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))
        self.verts=[Vector(p) for p in data["vertices"]]
        self.tree=BVHTree.FromPolygons(self.verts,data["faces"],all_triangles=True)
        self.mesh_data=data
        self.extrapolations=[]

    def grade_original(self,x,y):
        wtx,wty,wtz=self.project.world(x,y,0.)
        co,_,_,_=self.tree.ray_cast(Vector((wtx,wty,60.)),Vector((0,0,-1.)),100.)
        if co is None:
            point,_,_,distance=self.tree.find_nearest(Vector((wtx,wty,13.70)),20.)
            if point is None:
                return 13.73
            self.extrapolations.append((x,y,float(distance)))
            return point.z
        return co.z

    def boundary_distance(self,x,y,outline):
        p=Vector((x,y))
        ds=[]
        for a,b in zip(outline,outline[1:]+outline[:1]):
            av,bv=Vector(a),Vector(b)
            t=max(0.,min(1.,(p-av).dot(bv-av)/(bv-av).length_squared))
            ds.append((p-(av+(bv-av)*t)).length)
        return min(ds)

    def site_grade(self,x,y):
        if (x<=.22 and x>=-6.9 and 12.07<=y<=14.1):
            return self.project.z0-.30+.30*max(0.,min(1.,(x+6.1)/5.92))
        edge=self.boundary_distance(x,y,self.project.podium_outline)
        if 9.3<y<15.9 and x>65.60:
            tread=min(3,max(0,int((68.28-x)/.56)))
            return self.project.z0-.54+.135*tread
        original=self.grade_original(x,y)
        # Modest levelling at the retaining foot, tapered over the near apron.
        target=(13.71 if x<8 else 13.76 if x<45 else 13.72-(x-45)*.0104)
        weight=max(0.,1.-edge/4.3)*min(1.,self.boundary_distance(x,y,OUTER)/1.85)
        return original+(target-original)*weight

    def triangulate(self):
        outline=self.project.podium_outline
        segments=[OUTER,outline]
        coords=[]
        edges=[]
        key_index={}
        def index(v):
            key=tuple(round(x,7) for x in v)
            if key not in key_index:
                key_index[key]=len(coords)
                coords.append(Vector(v))
            return key_index[key]
        for polygon in segments:
            inds=[index(v) for v in polygon]
            edges.extend(zip(inds,inds[1:]+inds[:1]))
        for uv in ((-.42,17.0),(31.2,26.42),(65.98,17.0),(28.0,-1.59)):
            index(uv)
        for y in range(-5,30,2):
            for x in range(-8,70,2):
                if in_polygon(x,y,OUTER) and not in_polygon(x,y,outline):
                    index((x,y))
        # East porch, west ramp and down-to-basement carriageway are separate solids.
        for ring in [[(-10.88,12.07),(.101,12.07),(.101,14.1),(-10.88,14.1)],
                     [(65.599,10.50),(68.51,10.50),(68.51,15.53),(65.599,15.53)],
                     [(-6.8,3.69),(.101,3.69),(.101,8.18),(-6.8,8.18)]]:
            ids=[index(p) for p in ring]
            edges.extend(zip(ids,ids[1:]+ids[:1]))
        verts,_,faces,_,_,_=delaunay_2d_cdt(coords,edges,[],0,1e-6,False)
        chosen=[]
        for f in faces:
            x,y=(sum(verts[i][j] for i in f)/len(f) for j in (0,1))
            if not in_polygon(x,y,OUTER) or in_polygon(x,y,outline):
                continue
            if (-10.88<x<.101 and 12.07<y<14.10 or 65.599<x<68.51 and 10.50<y<15.53 or
                    -6.8<x<.101 and 3.69<y<8.18):
                continue
            chosen.append(tuple(f))
        used=sorted(set(i for f in chosen for i in f))
        indices={i:j for j,i in enumerate(used)}
        points=[(verts[i][0],verts[i][1],self.site_grade(*verts[i])) for i in used]
        return points,[tuple(indices[i] for i in f) for f in chosen]


def frozen_context(project):
    data=project.terrain.mesh_data
    points=[]
    faces=[]
    occupied=OUTER+OUTER[:1]
    for face in data["faces"]:
        center=[sum(data["vertices"][i][k] for i in face)/3 for k in range(3)]
        u,v,_=project.local(*center)
        if not in_polygon(u,v,occupied):
            faces.append(face)
    worldname="Frozen display terrain beyond work"
    project.diagnostic_mesh(worldname,data["vertices"],faces,project.context,"ground")


def site(project):
    dest=project.site
    z=project.z0
    source=("A-MAP","A-METRO","V01/校园显示地形","A-LAYOUT-INFER")
    ground=Batch("site-grade-apron-derived-from-frozen-tin","site",dest,source,"inferred",walk="support")
    points,faces=project.terrain.triangulate()
    ground.surface(points,faces,"paving")
    ground.finish()
    west=Batch("site-west-ramp-steps-and-threshold","site",dest,source,"inferred",walk="support")
    west.slab_ramp(-6.9,-6.1,12.07,14.10,z-.30,z-.30,.14)
    west.slab_ramp(-10.88,-6.1,12.07,14.10,project.terrain.grade_original(-10.88,13.06),z-.30,.14)
    west.slab_ramp(-6.1,-.18,12.07,14.10,z-.30,z,.16)
    west.slab_ramp(-.18,.11,12.07,14.10,z,z,.16)
    for j in range(2):
        west.box((-1.41+j*.35,10.02,z-.46),(-1.06+j*.35,11.61,z-.15+.15*j),"paving")
    west.box((-.69,10.02,z-.46),(.10,11.61,z),"paving")
    west.finish()
    wr=Batch("site-west-ramp-railing-and-side-curbs","trim",dest,source,"inferred",walk="obstacle")
    for v in (12.1,14.07):
        for i in range(7):
            x=-6.0+i*.937
            zz=project.site_grade(x,v)
            wr.center(x,v,zz,.17,.16,.067,"trim")
            wr.tube((x,v,zz+.045),(x,v,zz+.89),.031,"iron",8)
        wr.tube((-6.06,v,z+.59),(-.31,v,z+.89),.036,"iron",10)
    wr.finish()
    east=Batch("site-east-entry-steps-and-landing","site",dest,source,"inferred",walk="support")
    east.box((67.72,10.5,z-.70),(68.51,15.53,z-.54),"paving")
    for i in range(3):
        right=67.72-i*.49
        east.box((right-.49,10.50,z-.68),(right,15.53,z-.405+i*.135),"paving")
    east.box((65.599,10.5,z-.68),(66.25,15.53,z),"paving")
    east.finish()
    metro=Batch("site-metro-external-risers","site",dest,source,"photo_estimated",walk="support")
    for i in range(3):
        a=-2.25+.34*i
        base=project.site_grade(13.02,-2.35)-.11
        metro.box((10.73,a,base),(16.86,a+.34,z-(2-i)*.14),"paving")
    metro.finish()
    park=Batch("site-west-garage-carriageway","site",dest,("A-REPAIR","A-LAYOUT-INFER","V01/校园显示地形"),"inferred",walk="support")
    start_z=z-.28
    park.slab_ramp(-6.8,-.10,3.69,8.18,start_z,start_z,.16)
    park.slab_ramp(-.10,23.0,3.69,8.18,start_z,project.level_z["B1"],.24)
    park.finish()
    turn=Batch("site-west-garage-ramp-edge-walls","wall",dest,("A-REPAIR","A-LAYOUT-INFER"),"inferred",walk="obstacle")
    for v in (3.69,8.18):
        turn.box((-.11,v-.11,z-.73),(11.62,v+.109,z+.126),"concrete")
        turn.tube((-.08,v,z+.143),(11.6,v,z+.143),.059,"iron",8)
    turn.finish()
    wstart=project.terrain.grade_original(-10.88,ENTRY_Y)
    project.entry_points=[(-10.86,ENTRY_Y,wstart),(-8.55,ENTRY_Y,wstart+(z-.30-wstart)*(2.33/4.78)),
                          (-6.1,ENTRY_Y,z-.30),(-4.4,ENTRY_Y,project.site_grade(-4.4,ENTRY_Y)),
                          (-2.3,ENTRY_Y,project.site_grade(-2.3,ENTRY_Y)),(-.14,ENTRY_Y,z),
                          (.47,ENTRY_Y,z),(1.28,ENTRY_Y,z),(1.28,LEVEL_LOBBY,z)]
    east_entry=[(68.23,ENTRY_Y,z-.54),(67.49,ENTRY_Y,z-.405),(66.98,ENTRY_Y,z-.270),
                (66.49,ENTRY_Y,z-.135),(66.06,ENTRY_Y,z),(65.11,ENTRY_Y,z),
                (61.81,ENTRY_Y,z)]
    project.add_path("east-entrance-to-lobby","L1",east_entry)
    contacts=[("west-wall-foot",-0.42,17.0),("north-wall-foot",31.2,26.42),
              ("east-wall-foot",65.98,17.0),("south-wall-foot",28.0,-1.59),
              ("west-entrance",-0.14,ENTRY_Y),("east-lower-step",68.23,ENTRY_Y)]
    for key,x,y in contacts:
        height=project.site_grade(x,y)
        if key=="east-lower-step":
            height=z-.54
        project.site_contacts.append({"id":key,"xyz":project.world(x,y,height)})
    return points,faces


def stairs(project,level,next_level,core,x_left,x_right):
    z=project.level_z[level]
    top=project.level_z[next_level]
    risers=max(16,math.ceil((top-z)/.177))
    risers+=risers%2
    n=risers//2
    rise=(top-z)/risers
    tread=(TURN_Y-RUN_START)/n
    dest=project.level_collections[level]
    src=("A-2024-LEASE","A-LAYOUT-INFER")
    tread_mesh=Batch(f"{level}-{core}-two-flights-and-midlanding","stair",dest,src,"inferred",walk="support")
    rail=Batch(f"{level}-{core}-stair-handrails-and-posts","trim",dest,src,"inferred",walk="obstacle")
    points=[]
    centers=(x_left+1.25,x_right-1.25)
    for flight,center in enumerate(centers):
        s=1 if flight==0 else -1
        start=RUN_START if flight==0 else TURN_Y
        first=z+flight*n*rise
        w=1.64
        for j in range(n):
            y0=start+s*j*tread
            y1=start+s*(j+1)*tread
            h=first+(j+1)*rise
            tread_mesh.box((center-w/2,min(y0,y1),h-rise-.19),(center+w/2,max(y0,y1),h),"concrete")
            tread_mesh.box((center-w/2,min(y0,y1)+.007,h-.004),(center+w/2,max(y0,y1)-.008,h+.002),"trim")
            points.append((center,(y0+y1)/2,h+.002))
        for flank in (-1,1):
            x=center+flank*.786
            for j in (0,n//2,n-1):
                y=start+s*(j+.48)*tread
                h=first+(j+1)*rise
                rail.center(x,y,h+.003,.10,.119,.041,"iron")
                rail.tube((x,y,h+.034),(x,y,h+.943),.024,"iron",8)
            y0=start+s*.11
            y1=start+s*(n*tread-.11)
            rail.tube((x,y0,first+rise+.938),(x,y1,first+n*rise+.938),.043,"iron",10)
        if not flight:
            half=first+n*rise
            tread_mesh.box((x_left+.041,TURN_Y-.009,half-.25),(x_right-.040,TURN_BACK,half),"concrete")
            for x in centers:
                points.append((x,25.04,half))
    tread_mesh.finish()
    rail.finish()
    return [*points,(centers[1],20.78,top),(centers[1],LEVEL_LOBBY,top)]


def cores(project,level,z,top):
    dest=project.level_collections[level]
    src=("A-2024-LEASE","A-REPAIR","A-LAYOUT-INFER")
    shafts=Batch(level+"-stair-lift-shear-walls","wall",dest,src,"inferred",walk="obstacle")
    doors=Batch(level+"-core-open-doors","door",dest,src,"inferred",walk="obstacle")
    core_north=25.64 if level in ("B1","L1") else 26.50
    for side,(a,b) in (("west",WEST),("east",EAST)):
        entry_side=a if side=="west" else b
        support_side=b if side=="west" else a
        open_wall(shafts,"Y",entry_side,19.57,core_north,z,top,.21,[(LEVEL_LOBBY,1.38,2.19)],"concrete")
        outside=[(20.34,1.26,2.21)] if level=="RF" and side=="west" else []
        support_start=19.60 if outside else 19.69
        open_wall(shafts,"Y",support_side,support_start,core_north,z,top,.21,outside,"concrete")
        if outside:
            doorway(doors,"Y",support_side,20.34,1.26,z,2.21,1)
        open_wall(shafts,"X",19.69,a,b,z,top,.21,[],"concrete")
        if level=="RF":
            open_wall(shafts,"X",26.51,a,b,z,top,.21,[],"concrete")
        doorway(doors,"Y",entry_side,LEVEL_LOBBY,1.38,z,2.19,1 if side=="west" else -1)
        project.room(level+"-"+side.upper()+"-STAIR",level,side+" 疏散楼梯","stair","inferred",src,[a,b,19.7,26.51])
    if level=="RF":
        # Roof slab over the stair headhouses sits on their solid surrounding walls.
        cap=Batch("RF-stair-headhouse-caps","roof",project.roof,src,"inferred")
        for a,b in (WEST,EAST):
            cap.box((a-.14,19.54,top),(b+.14,26.66,top+.28),"porcelain")
        cap.finish()
    for i,(a,b,lo,hi) in enumerate(ELEVATORS):
        key=f"{level}-LIFT{i+1}"
        lobby=project.room(key,level,"货梯" if i==2 else "客梯","lift","inferred",src,[a,b,lo,hi])
        detail=Batch(key+"-door-car-panel-and-guide","equipment",dest,src,"inferred",key,walk="obstacle")
        open_wall(shafts,"Y",a,lo,hi,z,top,.16,[],"concrete")
        open_wall(shafts,"Y",b,lo,hi,z,top,.16,[],"concrete")
        open_wall(shafts,"X",hi,a,b,z,top,.174,[],"concrete")
        center=(a+b)/2
        open_wall(shafts,"X",lo,a,b,z,top,.18,[(center,1.23,2.21)],"concrete")
        for delta in (-.31,.31):
            detail.center(center+delta,lo+.052,z+.016,.61,.095,2.14,"iron")
        detail.center(center,lo-.06,z+.015,1.40,.137,.046,"trim")
        detail.center(center,lo-.055,z+2.195,1.42,.129,.131,"trim")
        detail.center(center+.76,lo-.115,z+.97,.125,.092,.326,"iron")
        detail.center(center+.76,lo-.165,z+1.088,.055,.026,.056,"trim")
        for x in (a+.23,b-.22):
            detail.center(x,hi-.25,z,.078,.094,top-z,"iron")
        detail.finish()
        lobby["fixture_ids"].append(detail.name)
    if level!="RF":
        toilets(project,level,z,top,shafts,doors)
    shafts.finish()
    doors.finish()


def toilets(project,level,z,top,walls,doors):
    src=("A-2024-LEASE","A-LAYOUT-INFER")
    dest=project.level_collections[level]
    for i,(a,b) in enumerate(((39.9,43.73),(43.73,47.59))):
        key=f"{level}-WC{i+1}"
        nm="南侧核心邻近卫间" if i==0 else "北侧核心邻近卫间"
        center=a+1.10
        open_wall(walls,"X",14.72,a,b,z,top,.16,[(center,1.01,2.15)],"porcelain")
        open_wall(walls,"Y",a,14.72,26.50,z,top,.13,[],"porcelain")
        if i==1:
            open_wall(walls,"Y",b,14.72,26.50,z,top,.13,[],"porcelain")
        doorway(doors,"X",14.72,center,1.01,z,2.15,1)
        kit=Batch(key+"-sanitary-equipment","equipment",dest,src,"inferred",key)
        for j in range(4):
            yy=18.7+j*1.65
            x=b-.63
            kit.center(x,yy,z,.4,.62,.10,"trim")
            kit.tube((x,yy,z+.075),(x,yy,z+.405),.197,"porcelain",16,radius_top=.219)
            kit.annular(x,yy,.145,.226,z+.403,.045,"trim",20)
            kit.center(x+.29,yy,z+.42,.24,.41,.345,"porcelain")
            kit.center(x-.65,yy+.58,z,.043,1.22,1.79,"pavilion")
        for j in range(2):
            y=16.27+j*.82
            kit.center(a+.37,y,z+.78,.50,.71,.084,"porcelain")
            kit.tube((a+.38,y,z+.86),(a+.38,y,z+1.008),.019,"iron",8)
            kit.center(a+.11,y,z+1.11,.049,.63,.61,"trim")
        kit.finish()
        room=project.room(key,level,nm,"sanitary","inferred",src,[a,b,14.72,26.5])
        room["fixture_ids"].append(kit.name)
        room["door_approach"]=[center,14.72,z]
        room["door_clear_width_m"]=.90


def circuit(project):
    ordered=[l["id"] for l in project.levels]
    west={i:stairs(project,i,j,"west",*WEST) for i,j in zip(ordered,ordered[1:])}
    east={i:stairs(project,i,j,"east",*EAST) for i,j in zip(ordered,ordered[1:])}
    z=project.z0
    zB=project.level_z["B1"]
    def climb():
        prev=project.entry_points[:]
        for l,m in zip(ordered[1:],ordered[2:]):
            zz=project.level_z[l]
            prev+= [(WEST[0]+1.25,LEVEL_LOBBY,zz),(WEST[0]+1.25,21.24,zz)]
            prev+=west[l]
            elev=project.level_z[m]
            ends=[(1.32,LEVEL_LOBBY,elev),(1.32,13.12 if m!="RF" else 19.86,elev)]
            project.add_path("west-entry-to-"+m,m,prev+ends)
    climb()
    project.add_path("west-entry-to-L1","L1",project.entry_points)
    upper_west_x=WEST[1]-1.25
    rev=west["B1"]
    lower=list(reversed(rev[:-2]))
    project.add_path("west-entry-to-B1","B1",project.entry_points+[(upper_west_x,LEVEL_LOBBY,z),
        (upper_west_x,20.78,z)]+lower+[(WEST[0]+1.25,21.24,zB),
                                     (WEST[0]+1.25,LEVEL_LOBBY,zB),(1.32,LEVEL_LOBBY,zB),(1.32,13.12,zB)])
    x_edge=54.35
    for l,m in zip(ordered[1:],ordered[2:]):
        zz,upper=project.level_z[l],project.level_z[m]
        chain=[(x_edge,LEVEL_LOBBY,zz),(EAST[0]+1.25,LEVEL_LOBBY,zz),(EAST[0]+1.25,21.24,zz)]
        chain+=east[l]
        chain.append((x_edge,LEVEL_LOBBY,upper))
        project.add_path(f"east-core-{l}-to-{m}",m,chain)
    roof_z=project.level_z["RF"]
    # A short final roof route carries the corridor trajectory from the stair to the historic room.
    project.add_path("roof-west-classroom-door","RF",[(WEST[1]-1.25,20.34,roof_z),
        (WEST[1]-.55,20.34,roof_z),(8.28,20.34,roof_z),(9.27,20.34,roof_z)],.34)





