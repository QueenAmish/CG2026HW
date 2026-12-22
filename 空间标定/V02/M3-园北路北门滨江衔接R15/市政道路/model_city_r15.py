"""Add the independently planned street, waterfront and box tunnel to Blender."""

from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from project_r15 import CITY, read


COLLECTION = "R15 · 北门滨江市政道路"
CLAY={"carriageway":(.35,.37,.37,1),"paving":(.59,.61,.60,1),
      "concrete":(.62,.62,.60,1),"structure":(.51,.54,.54,1),
      "soft":(.42,.47,.43,1),"marking":(.83,.82,.78,1),
      "marking_yellow":(.51,.50,.46,1),"hardware":(.31,.36,.36,1),
      "river":(.31,.41,.42,1),"lens":(.88,.88,.85,1)}


def material(role):
    name="R15 · 市政白模 · "+role
    out=bpy.data.materials.get(name)
    if out is None:
        out=bpy.data.materials.new(name)
        out.diffuse_color=CLAY[role]
        out.roughness=.74
    return out


def group(parent,name):
    child=bpy.data.collections.new(name)
    parent.children.link(child)
    return child


def mesh(col,label,verts,faces,code,role,level,status="photo_estimated"):
    model=bpy.data.meshes.new(label)
    model.from_pydata(verts,[],faces)
    model.update()
    model.materials.append(material(role))
    obj=bpy.data.objects.new(label,model)
    col.objects.link(obj)
    obj["component_id"]="R15/CITY/"+code
    obj["r15_role"]=role
    obj["network_layer"]=level
    obj["geometry_revision"]="R15-NORTH-CITY-02"
    obj["evidence_state"]=status
    obj["projection"]="V01/EPSG:32649 · EGM2008 display"
    m=model.uv_layers.new(name="R15 V01 米制",do_init=False)
    loops=np.empty(len(model.loops),np.int32)
    model.loops.foreach_get("vertex_index",loops)
    xyz=np.asarray(verts,dtype=float)[loops]
    # XY metric projection on paving; retain metric height on walls.
    data=np.empty(2*len(loops),np.float32)
    data[0::2]=xyz[:,0]-180.
    data[1::2]=(xyz[:,1]-660.) if role!="structure" else (xyz[:,1]-660.)*.16+xyz[:,2]
    m.uv.foreach_set("vector",data)
    return obj


def planar(col,label,xyz,code,role,level,depth=0.):
    q=np.asarray(xyz,dtype=np.float64)
    zcross=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])[:,2]
    q[zcross<0]=q[zcross<0][:,[0,2,1]]
    q=q[abs(zcross)>1.e-9]
    vertices,inverse=np.unique(np.round(q.reshape(-1,3),6),axis=0,return_inverse=True)
    f=inverse.reshape(-1,3)
    faces=list(map(tuple,f))
    if depth:
        ids=len(vertices)
        edges=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
        _,first,c=np.unique(np.sort(edges,axis=1),axis=0,return_index=True,return_counts=True)
        for a,b in edges[first[c==1]]:
            faces.append((a,a+ids,b+ids,b))
        faces.extend(map(tuple,f[:,[2,1,0]]+ids))
        vertices=np.vstack((vertices,vertices-[0.,0.,depth]))
    return mesh(col,label,vertices.tolist(),faces,code,role,level)


def solid_run(vertices,faces,sections):
    offset=len(vertices)
    sections=np.asarray(sections,dtype=float)
    n=len(sections[0])
    assert len(sections)>=2 and n>=3
    vertices.extend(sections.reshape(-1,3))
    faces.append(tuple(range(offset+n-1,offset-1,-1)))
    for i in range(len(sections)-1):
        a=offset+i*n
        b=a+n
        for j in range(n):
            k=(j+1)%n
            faces.append((a+j,a+k,b+k,b+j))
    end=offset+(len(sections)-1)*n
    faces.append(tuple(range(end,end+n)))


def beam_sections(stations,width,low,high):
    p=np.asarray(stations,dtype=float)
    slope=np.gradient(p[:,:2],axis=0)
    slope/=np.maximum(np.linalg.norm(slope,axis=1,keepdims=True),1.e-8)
    offset=np.c_[-slope[:,1],slope[:,0]]
    a=p[:,:2]-offset*width/2.
    b=p[:,:2]+offset*width/2.
    return np.stack((np.c_[a,low],np.c_[b,low],np.c_[b,high],np.c_[a,high]),axis=1)


def run_object(col, label, sections, code, role, level, state="photo_estimated"):
    vs,fs=[],[]
    solid_run(vs,fs,sections)
    return mesh(col,label,np.asarray(vs).tolist(),fs,code,role,level,state)


def capsule_cuts(p,spacing,size,start=0.):
    lengths=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p[:,:2],axis=0),axis=1))]
    for distance in np.arange(start,lengths[-1],spacing):
        end=min(distance+size,lengths[-1])
        if end-distance<.025:
            continue
        f=lengths[(lengths>distance)&(lengths<end)]
        x=np.r_[distance,f,end]
        yield np.column_stack([np.interp(x,lengths,p[:,i]) for i in range(3)])


def tunnel_structures(col,data):
    for side in ("north","south"):
        path=np.asarray(data["wall_"+side],float)
        road,wall=path[:,2],path[:,3]
        direction=(1. if side=="north" else -1.)
        edge=path[:, :2].copy()
        edge[:,1]+=direction*.27
        # A structural retaining wall is required only where the original route is below grade.
        active=(path[:,0]>=-38.) & (path[:,0]<=386.)
        t=edge[active]
        v=road[active]-.19
        w=wall[active]
        run_object(col,"车道挡墙 · "+side,beam_sections(t,.44,v,w),"STRUCT/WALL/"+side,"structure",-1)
        railing(col,edge,np.c_[path[:,0],path[:,1],wall],road,side)
    top=np.asarray(data["roof_stations"],float)
    run_object(col,"箱涵连续顶板",beam_sections(top,27.,top[:,2]-.50,top[:,2]),"STRUCT/BOX/ROOF","structure",-1)
    for name,end in (("west",top[0]),("east",top[-1])):
        # The parapet edge follows the covered-box projection at the photo-aligned portal.
        edge=np.array([[end[0],end[1]-13.5],[end[0],end[1]+13.5]])
        run_object(col,"洞口横梁 · "+name,beam_sections(edge,.51,[end[2]-.69]*2,[end[2]+.17]*2),
                   "STRUCT/PORTAL/"+name,"structure",-1)
        walk=np.asarray(data["slow_covered_structure"])
        pedestrian_y=float(np.interp(end[0],walk[:,0],walk[:,1]))
        for j,y in enumerate((min(end[1]-13.27,pedestrian_y-1.85),end[1]+13.27)):
            p=np.asarray([[end[0]-.22,y],[end[0]+.22,y]])
            run_object(col,"洞口翼墙头",beam_sections(p,.49,[end[2]-8.05]*2,[end[2]+.17]*2),
                       f"STRUCT/PORTAL/{name}/PIER{j+1}","structure",-1)
    for off in (-5.17,4.95):
        positions=top.copy()
        positions[:,1]+=off
        positions[:,2]-=.62
        v,f=[],[]
        for ribbon in capsule_cuts(positions,5.8,1.08,1.2):
            layer=ribbon[:,2]
            solid_run(v,f,beam_sections(ribbon,.19,layer-.025,layer+.055))
        lamp=mesh(col,"箱涵嵌顶灯具",np.asarray(v).tolist(),f,
                  "STRUCT/LAMPS/LEFT" if off<0 else "STRUCT/LAMPS/RIGHT","lens",-1,"inferred")
        lamp["fixture_profile"]="preview_during_finishing"
    slow=np.asarray(data["slow_stations"])
    for side in (-1,1):
        v=slow.copy()
        v[:,1]+=side*1.42
        run_object(col,"慢行下穿侧收边",beam_sections(v,.135,v[:,2]-.08,v[:,2]+.105),
                   f"STRUCT/SLOW/{side:+d}","concrete",-1)
    for name,line in data["slow_open_walls"].items():
        v=np.asarray(line)
        run_object(col,"独立慢行口承托边墙",beam_sections(v,.23,v[:,2]-.17,v[:,3]),
                   "STRUCT/SLOW/OPEN/"+name,"structure",-1)
    indoor=np.asarray(data["slow_covered_structure"])
    z=indoor[:,2]
    for side in (-1,1):
        v=indoor.copy()
        v[:,1]+=1.56*side
        run_object(col,"慢行廊道内衬",beam_sections(v,.21,z-.09,z+3.14),
                   f"STRUCT/SLOW/COVER/WALL{side:+d}","structure",-1,"inferred")
    run_object(col,"慢行廊道的独立上盖",beam_sections(indoor,3.31,z+3.00,z+3.19),
               "STRUCT/SLOW/COVER/ROOF","structure",-1,"inferred")
    for name,ped,parent in (("west",indoor[0],top[0]),("east",indoor[-1],top[-1])):
        edge=np.asarray([[parent[0]-.20,ped[1]],[parent[0]+.20,ped[1]]])
        run_object(col,"慢行廊上盖与外箱涵的端墙",
                   beam_sections(edge,3.32,[ped[2]+3.00]*2,[parent[2]+.14]*2),
                   "STRUCT/SLOW/COVER/HEAD/"+name,"structure",-1,"inferred")
    lamp_path=np.c_[indoor[:,0],indoor[:,1],z+2.96]
    verts,faces=[],[]
    for run in capsule_cuts(lamp_path,6.1,.77,2.0):
        h=run[:,2]
        solid_run(verts,faces,beam_sections(run,.135,h-.019,h+.025))
    mesh(col,"慢行廊道照明体",np.asarray(verts).tolist(),faces,
         "STRUCT/SLOW/COVER/LAMPS","lens",-1,"inferred")


def railing(col,edge,path,road,side):
    v,f=[],[]
    ranges=((-34.,124.4),(225.4,377.))
    for a,b in ranges:
        sel=(path[:,0]>=a)&(path[:,0]<=b)&(path[:,2]-road>.35)
        r=np.c_[edge[sel],path[sel,2]]
        if len(r)<2:
            continue
        for z in (.32,.81):
            solid_run(v,f,beam_sections(r,.055,r[:,2]+z-.028,r[:,2]+z+.028))
        for post in capsule_cuts(r,2.62,.075,.21):
            solid_run(v,f,beam_sections(post,.078,post[:,2]-.06,post[:,2]+.845))
    if v:
        mesh(col,"开口段栏杆 · "+side,np.asarray(v).tolist(),f,"HARDWARE/CUT/"+side,"hardware",0,"inferred")


def city_edges(col,data):
    shore=np.asarray(data["bank_stations"],float)
    collar=np.asarray(data["campus_west_collar"])
    run_object(col,"校园沿墙与滨江引道的承托接沿",beam_sections(collar,.095,collar[:,2],collar[:,3]),
               "GROUND/CAMPUS-WEST-COLLAR","structure",0,"inferred")
    run_object(col,"珠江岸壁",beam_sections(shore,.42,shore[:,2]-2.95,shore[:,2]+.058),
               "WATER/QUAY/WALL","structure",0)
    run_object(col,"珠江岸壁压顶",beam_sections(shore,.55,shore[:,2]+.025,shore[:,2]+.148),
               "WATER/QUAY/COPING","structure",0)
    # Limit rail geometry to the verified promenade frontage; leave the ferry access open.
    v,f=[],[]
    for min_x,max_x in ((75.,119.5),(159.,324.)):
        selected=(shore[:,0]>=min_x)&(shore[:,0]<=max_x)
        p=shore[selected].copy()
        p[:,1]-=.27
        if len(p)<2:
            continue
        for dz in (.24,.52,.91):
            solid_run(v,f,beam_sections(p,.049,p[:,2]+dz-.021,p[:,2]+dz+.021))
        for post in capsule_cuts(p,2.17,.076,.15):
            solid_run(v,f,beam_sections(post,.075,post[:,2]-.024,post[:,2]+.94))
    if v:
        mesh(col,"滨江慢行栏杆",np.asarray(v).tolist(),f,"HARDWARE/QUAY","hardware",0,"photo_estimated")


def ferry_access(col,data):
    dock=data["ferry_dock"]
    for key in ("west_walk","east_walk"):
        path=np.asarray(dock[key])
        z=path[:,2]
        run_object(col,"中大码头临水廊桥",beam_sections(path,2.15,z-.21,z),
                   "FERRY/"+key,"concrete",0)
        direction=np.gradient(path[:,:2],axis=0)
        direction/=np.linalg.norm(direction,axis=1,keepdims=True)
        across=np.c_[-direction[:,1],direction[:,0]]
        for sign in (-1.,1.):
            edge=np.c_[path[:,:2]+across*sign*.98,z]
            v,f=[],[]
            for lift in (.38,.95):
                solid_run(v,f,beam_sections(edge,.058,z+lift-.027,z+lift+.027))
            for post in capsule_cuts(edge,1.57,.078,.20):
                cap=post[:,2]
                solid_run(v,f,beam_sections(post,.073,cap-.03,cap+.988))
            mesh(col,"码头廊桥栏杆",np.asarray(v).tolist(),f,
                 f"FERRY/RAIL/{key}/{sign:+.0f}","hardware",0,"inferred")
    pontoon=np.asarray(dock["pontoon"])
    run_object(col,"中大码头浮趸 · 外部",beam_sections(pontoon,9.0,pontoon[:,2]-.71,pontoon[:,2]),
               "FERRY/PONTOON","concrete",0)
    header=np.asarray(dock["shore_header"])
    run_object(col,"码头岸站的轻型顶棚",beam_sections(header,6.15,header[:,2]+3.16,header[:,2]+3.38),
               "FERRY/SHORE-CANOPY","structure",0)
    v,f=[],[]
    for position in np.linspace(header[0],header[-1],5):
        for y in (position[1]-2.65,position[1]+2.65):
            a=np.asarray([[position[0]-.075,y],[position[0]+.075,y]])
            solid_run(v,f,beam_sections(a,.153,[position[2]-.08]*2,[position[2]+3.23]*2))
    mesh(col,"岸站顶棚立柱",np.asarray(v).tolist(),f,"FERRY/SHORE-POSTS","hardware",0,"inferred")


def markings(col,data):
    for name,points in data["markings"].items():
        p=np.asarray(points,float)
        v,f=[],[]
        if "lanes" in name:
            slices=capsule_cuts(p,9.0,3.5,.9)
        else:
            slices=[p]
        for line in slices:
            z=line[:,2]
            solid_run(v,f,beam_sections(line,.125,z-.003,z+.001))
        mesh(col,"车道标线 · "+name,np.asarray(v).tolist(),f,"MARKING/"+name,
             "marking_yellow" if name.startswith("median") else "marking",-1,"inferred")


def apply(scene):
    if scene.get("R15_city_applied"):
        raise ValueError("Apply the city overlay once to a fresh R14 scene.")
    p=read(CITY/"市政道路装配.json")
    g=group(scene.collection,COLLECTION)
    top=group(g,"R15 · 滨江上盖、步道及岸壁")
    below=group(g,"R15 · 城市机动车道和慢行隧道")
    state={}
    with np.load(CITY/"市政分层铺面.npz") as meshdata:
        for k,count in p["meshed_triangle_count"].items():
            z=-1 if k.startswith(("carriage","slow_")) else 0
            role=("river" if k=="pearl_water" else "soft" if k in ("withheld_planting","registered_context") else
                  "carriageway" if k=="promenade" else
                  "carriageway" if k=="carriageway" or k.startswith(("link_","slow_grade")) else
                  "concrete" if k=="slow_covered_concrete" else "paving")
            depth=.19 if k=="carriageway" or k.startswith(("link_","slow_")) else 0.
            obj=planar(top if z==0 else below,"市政铺面 "+k,meshdata[k],
                       "GROUND/"+k,role,z,depth)
            obj["r15_slow_covered"]=(k=="slow_covered_concrete")
            obj["r15_ground_input"]=p["raw_osm_sha256"]
            state[k]=obj["component_id"]
    tunnel_structures(below,p)
    markings(below,p)
    city_edges(top,p)
    ferry_access(top,p)
    scene["R15_city_applied"]=p["revision"]
    return {"revision":p["revision"],"surface_components":state,"areas_m2":p["areas_m2"]}
