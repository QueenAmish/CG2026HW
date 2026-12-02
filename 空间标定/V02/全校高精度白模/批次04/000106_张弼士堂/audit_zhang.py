"""Read 486 from disk and verify its specific door, roof and exhibit interfaces."""

import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/"共享"))
from check_model import make_tree


def load(name):
    return json.loads((HERE/name).read_text(encoding="utf-8"))


def check(valid,message):
    if not valid:
        raise ValueError(message)


def setup_frame():
    ring=load("campus_input.json")["frozen_plan"]["coordinates"][0]
    area=xc=yc=0.
    for (x,y),(u,v) in zip(ring,ring[1:]):
        weight=x*v-u*y
        area+=weight
        xc+=(x+u)*weight
        yc+=(y+v)*weight
    origin=Vector((xc/(3*area),yc/(3*area),0))
    east=(Vector((*ring[1],0))-Vector((*ring[0],0))).normalized()
    north=Vector((-east.y,east.x,0))
    def world(x,y,z):
        return origin+east*x+north*y+Vector((0,0,z))
    def local(v):
        p=v-origin
        return (p.dot(east),p.dot(north),p.z)
    return world,local,north


def verify():
    bpy.ops.wm.open_mainfile(filepath=str(HERE/"model.blend"),load_ui=False)
    collection=bpy.data.collections["Campus_Model"]
    objects={ob["component_id"]:ob for ob in collection.all_objects if ob.type=="MESH"}
    graph=bpy.context.evaluated_depsgraph_get()
    world,local,north=setup_frame()
    def tree(where):
        return make_tree([obj for identity,obj in objects.items() if where(identity,obj)],graph)
    support=tree(lambda _,o:o.get("walk_role") in {"support","both"})
    wall=tree(lambda _,o:o.get("walk_role") in {"obstacle","both"})
    pure_roof=tree(lambda _,o:o.get("role")=="roof")
    entrances=load("平面屋面与接地对照.json")["site"]["portals"]
    portal=[]
    for side in (-1,1):
        x=14.52*side
        errors=[]
        for u in (-.46,-.23,0,.23,.46):
            for y in (-9.58,-9.28,-8.97,-8.31,-7.91,-7.805,-7.78,-7.750,-7.742,-7.56,-7.34):
                p=support.ray_cast(world(x+u,y,15.97),Vector((0,0,-1)),.089)[0]
                check(p is not None,f"券门门槛存在未承托面 {side}, {u:.3f}, {y:.3f}")
                errors.append(abs(p.z-15.91))
        check(max(errors)<.001,f"券门平台与室内楼面高差 {side}")
        rays=0
        for u in (-.43,-.215,0,.215,.43):
            for height in (.32,.84,1.36,1.82):
                p=wall.ray_cast(world(x+u,-9.88,15.91+height),north,3.33)[0]
                check(p is None,"三道券门中至少一处未贯通")
                rays+=1
        foot=entrances[f"{side:+d}"]["foot_y_local_m"]
        edges=0
        for u in (-1.092,1.092):
            for f in (.07,.19,.35,.50,.68,.87):
                y=foot+(-9.88-foot)*f
                p=support.ray_cast(world(x+u,y,16.25),Vector((0,0,-1)),3.)[0]
                check(p is not None,"踏步侧边存在缺失的地表接合带")
                edges+=1
        portal.append({"branch":side,"support_samples":len(errors),"max_z_error_m":max(errors),
                       "open_passage_rays":rays,"outside_stair_seam_ground_checks":edges})

    photo_errors=[]
    for sign_x in (-1,1):
        for sign_y in (-1,1):
            for t in (.046,.118,.232,.359,.463,.628,.781,.89,.974):
                x=sign_x*(18.60-(18.60-14.67)*t)
                y=sign_y*8.80*(1-t)
                predicted=27.54+3.41*(.64*t+.36*t*t)
                for epsilon in (-.021,0.,.021):
                    at=pure_roof.ray_cast(world(x,y+epsilon,34),Vector((0,0,-1)),8.)[0]
                    check(at is not None,"主屋面斜脊旁有裸漏")
                    photo_errors.append(at.z-predicted)
    check(max(abs(z) for z in photo_errors)<.20,"主屋面檐角接合异常")

    ink=tree(lambda identity,_:identity.startswith("facade.S.seal_script_plaque/"))
    carved=uncut=0
    for i in range(19):
        for j in range(66):
            x=-.782+.038*i
            z=20.18+.043*j
            hit=ink.ray_cast(world(x,-8.35,z),north,.75)[0]
            check(hit is not None,"匾面存在开透")
            y=local(hit)[1]
            if abs(y-(-7.875+.016))<.002:
                carved+=1
            elif abs(y-(-7.875-.039))<.002:
                uncut+=1
    check(carved>=35 and uncut>=100,"匾字照片描形未在实体形成稳定深度")

    seats=[o for name,o in objects.items() if name.startswith("room.305.seat.") and name.endswith("/upholstery")]
    check(len(seats)==24,"305 模型活动位发生数量变化")
    screen=objects["lecture.305.front_joinery/display"]
    actual=[local(screen.matrix_world@v.co) for v in screen.data.vertices]
    sizes=[max(p[i] for p in actual)-min(p[i] for p in actual) for i in (1,2)]
    check(max(abs(x-y) for x,y in zip(sizes,(2.652,1.609)))<.0002,"305 屏幕白模尺寸回读有误")
    path=HERE/"专项保存回读.json"
    result={"passed":True,"top_hip_seam_rays":len(photo_errors),"roof_near_hip_z_remainder_minmax_m":[min(photo_errors),max(photo_errors)],
            "portal_checks":portal,"plaque_character_hits":carved,"plaque_face_hits":uncut,
            "room305_display_movable_seats":len(seats),"room305_display_screen_m":sizes}
    path.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result,ensure_ascii=False))


if __name__=="__main__":
    verify()
