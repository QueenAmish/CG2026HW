"""Independent geometry checks on the saved R11 mesh. No procedural regeneration in this process."""
import sys,math,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy,numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from integration import read,write,digest,TARGET
from songtao_shell import Rail,INFO,PART
import vertical_probe as vp
from hall_probe import support_checks,path_clear,key as hall_key
from hall_repair import PART as HALL


def demand(condition,message):
    if not condition:raise ValueError(message)


def world_tree(obj):
    m=obj.data
    m.calc_loop_triangles()
    return BVHTree.FromPolygons([obj.matrix_world@v.co for v in m.vertices],
            [t.vertices[:] for t in m.loop_triangles],all_triangles=True)


def height(tree,pt,low=10.,sign=1,reach=20.):
    p=tree.ray_cast((float(pt[0]),float(pt[1]),low),(0,0,sign),reach)[0]
    return p.z if p is not None else None


def arcade(objects,ctrl):
    data=ctrl["arcade"]
    line=Rail(data["axis"])
    width=line.span/6.
    underside=world_tree(objects["R11.359.arcade.soffit"])
    posts=world_tree(objects["R11.359.arcade.pier7"])
    arch=world_tree(objects["R11.359.arcade.spandrel"])
    ground=world_tree(objects["north-arcade-platform"])
    oldroof=world_tree(objects["north-arcade-eaves"])
    oldarch=world_tree(objects["north-arcade-arches"])
    old=[]
    for i in range(7):
        p=line.at((i+.5)*line.span/7.,0.,17.6)
        low=height(oldarch,p,17.58,-1)
        high=height(oldroof,p,17.58,1)
        if low and high:old.append(high-low)
    joints=[]
    for i in range(7):
        for dx in (-.18,0,.18):
            for dy in (-.18,0,.18):
                p=line.at(width*i+dx,dy,0.)
                a=height(ground,p,15.,-1)
                b=height(posts,p,12.,1)
                c=height(posts,p,18.,-1)
                d=height(underside,p,16.3,1)
                demand(None not in [a,b,c,d],f"石墩 {i} 无落点")
                joints.append([i,dx,dy,b-a,d-c])
    tops=[]
    for i in range(6):
        for j in range(1,70):
            for d in (-.23,0,.23):
                s=(i+.5)*width+data["opening_width_m"]*(j/70.-.5)
                p=line.at(s,d,0.)
                low=height(arch,p,14.4,1)
                hi=height(arch,p,18.1,-1)
                base=height(underside,p,16.,1)
                demand(None not in [low,hi,base],f"雨棚支承出现空段 {i} {j}")
                tops.append([i,s,d,base-hi,low-13.45])
    # Read continuous openings on both sides of the stone piers, independently of module labels.
    states=[]
    for i in range(1001):
        p=line.at(line.span*i/1000,0.,0.)
        states.append(height(posts,p,14.3,-1,1.1) is not None)
    openings=sum(1 for i in range(1,len(states)) if states[i-1] and not states[i])
    demand(openings==6,f"实际开间数量 {openings}")
    gaps=[v[-2] for v in joints]+[v[-1] for v in joints]+[v[-2] for v in tops]
    demand(max(gaps)<.001 and min(gaps)>-.029,"北拱支承/收口失败")
    return {"before_crown_gaps_m":old,"openings":openings,"posts":7,"post_support_points":len(joints),
            "spandrel_soffit_samples":len(tops),"min_intrados_clearance_m":min(v[-1] for v in tops),
            "positive_gaps":sum(g>.001 for g in gaps),"max_controlled_overlap_m":-min(gaps)}


def roof(objects,stats):
    band=world_tree(objects["R11.359.skylight.flash"])
    roof=world_tree(objects["R11.359.reformed.eaves"])
    wall=world_tree(objects["R11.359.tier.gables"])
    ring=INFO["skylight"]
    levels=[]
    for p,q in zip(ring,ring[1:]+ring[:1]):
        for t in (.2,.5,.8):
            x,y,z=Vector(p).lerp(Vector(q),t)
            up=height(band,(x,y),35.3,-1,3.2)
            low=height(band,(x,y),33.1,1,2.)
            demand(up is not None and low is not None and up>=z and low<33.65,"天窗泛水断续")
            levels.append(up-z)
    samples=[]
    for name in ("east","west"):
        r=Rail(INFO[name])
        for s in np.linspace(.1,r.span-.1,209):
            p=r.at(s,-.13,0.)
            bottom=height(wall,p,29.15,1,4.)
            top=height(wall,p,33.30,-1,4.)
            demand(bottom is not None and top is not None and bottom<29.40 and top>=32.74,f"退台 {name} 支承断续")
            samples.append([bottom,top])
    r=Rail(INFO["south"])
    eaves={}
    for cfg in stats["eaves"][:2]:
        points=[]
        for u in np.linspace(.1,r.span-.1,180):
            for off in [.01,cfg["reach"]*.5,cfg["reach"]-.10]:
                p=r.at(u,off,0.)
                h=height(roof,p,cfg["z"]-.8,1,2.)
                demand(h is not None,"檐底不连续")
                points.append(h)
        eaves[cfg["location"]]={"checks":len(points),"projected_m":cfg["reach"],
                                "low_m":min(points),"high_m":max(points)}
    return {"skylight_contacts":len(levels),"skylight_overlap_bounds_m":[min(levels),max(levels)],
            "gables":len(samples),"eaves":eaves,"barrel_rows":stats["rib_rows"]}


def walk_check(probe,path):
    d=vp.path_detail(probe,path)
    return {"test_count":d["body"]["test_count"],"body_hits":d["body"]["hit_count"],
            "clearance_fail":d["headroom"]["below_probe_height_count"],"first_obstacles":d["body"]["hits"][:2],
            "support_failures":len(d["support"]["failures"]),"first_bad_supports":d["support"]["failures"][:2]}


def access(probe,ctrl):
    routes={}
    for side,entry in (("west",400.00),("east",404.0)):
        path=[]
        for k in range(157):
            y=391.5-k*.14
            x=entry
            if y<367.97: x+=min(1.,(367.97-y)/1.94)*(403.26-entry)
            z=probe.ray((x,y,14.55),(0.,0.,-1.),8.)[0]
            if not z:raise RuntimeError(f"北广场缺地面 {x} {y}")
            path.append((x,y,z[2]))
        for k in range(1,39):
            y=path[0][1]-(156+k)*.14
            x=entry+(403.26-entry)*min(1.,max(0.,(367.92-y)/1.94))
            z=probe.ray((x,y,14.55),(0,0,-1),8.)[0]
            if not z:raise RuntimeError("北门无支承")
            path.append((x,y,z[2]))
        result=walk_check(probe,path)
        result["max_step"]=max(abs(p[2]-q[2]) for p,q in zip(path,path[1:]))
        result["trajectory"]=path
        routes[side]=result
    return routes


def check_master(scene,receipt):
    by_id=vp.by_id(scene)
    ctrl=receipt["steps"]["songtao_shell"]
    data={"arcade":arcade(by_id,ctrl),"roof":roof(by_id,ctrl)}
    print("ARCADE",data["arcade"],flush=True)
    probe=vp.Probe(scene)
    routes=access(probe,ctrl)
    data["entrance"]=routes
    for key,row in routes.items():print("ROUTE",key,{k:v for k,v in row.items() if k!="trajectory"},flush=True)
    pre=read(ROOT/"松涛园交通/保存版通行回读_修正.json")
    traversals={}
    for cat in ("stairs","escalators","horizontal_connections"):
        for name,row in pre[cat].items():
            if "stations" not in row:continue
            traversals[name]=walk_check(probe,row["stations"])
    print("UPPER",len(traversals),{k:v for k,v in traversals.items() if v["body_hits"] or v["support_failures"]},flush=True)
    data["vertical_routes"]=traversals
    below=vp.basement_ground_readback(scene,receipt["steps"]["vertical_repair"])
    data["basement"]={k:v for k,v in below.items() if not isinstance(v,list)}
    print("BASEMENT",data["basement"],flush=True)
    hall={hall_key(o):o for o in scene.objects if o.get("part_id")==HALL and o.type=="MESH"}
    data["hall"]=support_checks(hall)
    data["hall_paths"]=path_clear([hall[k] for k in receipt["steps"]["hall_repair"]["new_components"]])
    return data


def main():
    full="--full" in sys.argv
    target=TARGET if full else ROOT/"工作/白模检查.blend"
    receipt=read(ROOT/("复核/集成记录.json" if full else "工作/白模检查.json"))
    sha=digest(target)
    demand(sha==receipt["sha256"],"文件指纹不同")
    bpy.ops.wm.open_mainfile(filepath=str(target),use_scripts=False,load_ui=False)
    scene=bpy.context.scene
    data=check_master(scene,receipt)
    verdict=True
    for group in [data["entrance"],data["vertical_routes"]]:
        for row in group.values():
            verdict &= not any(row[k] for k in ("body_hits","support_failures","clearance_fail"))
    verdict &= max(row["max_step"] for row in data["entrance"].values()) < .211
    verdict &= data["basement"]["remaining_ground_inside_grid_samples"]==0
    verdict &= all(not r["new_obstacles"] for r in data["hall_paths"].values())
    data.update({"sha256":sha,"passed":verdict})
    write(ROOT/("复核/总装实体验收.json" if full else "复核/素模实体验收.json"),data)
    demand(verdict,"样板通行需修订")
    print("R11 STRUCTURE VERIFIED",sha)

if __name__=="__main__":main()
