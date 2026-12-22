
"""Reopen 117 and check the four-bed room fittings against the authored geometry."""

from hashlib import file_digest
from math import hypot
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from verify_saved import tree,world_points
from fixtures import RoomFrame
from yard_layout import YardPlan


def audit(root):
    def read(path):
        return json.loads(path.read_text("utf-8"))
    doc=read(root/"model.json")
    inputs=read(root/"campus_input.json")
    frame=YardPlan(inputs["frozen_plan"])
    blend=root/"model.blend"
    bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    bpy.context.view_layer.update()
    objects={obj["component_id"]:obj for obj in bpy.data.collections["Campus_Model"].all_objects}
    slab=tree([o for o in objects.values() if o["role"] in ("floor","roof")])
    levels={l["id"]:l["floor_z_m"] for l in doc["levels"]}

    reports=[]
    for room in doc["rooms"]:
        if room.get("design_beds")!=4:
            continue
        key=room["id"]
        z0=levels[room["level"]]
        fr=RoomFrame(*room["room_frame"]["location"],z0)

        def point(x,y,z):
            return Vector(frame.xyz(fr.xyz((x,y,z))))

        def local(obj):
            points=world_points(obj)
            return [(fr.dir*(u-fr.x),fr.dir*(v-fr.y),p.z-z0)
                    for p in points for u,v in [frame.uv(p.x,p.y)]]

        def probe(bvh,a,b):
            u,v=point(*a),point(*b)
            ray=v-u
            return bvh.ray_cast(u,ray.normalized(),ray.length)[0]

        locker=tree([objects[key+"-entrance-lockers"]])
        front=2.73+fr.width-3.65
        depths=[]
        supports=[]
        for y in (.26,.83,1.40):
            v_center=y+.282+.10
            support=probe(slab,(front+.14,v_center,.07),(front+.14,v_center,-.10))
            assert support is not None and abs(support.z-z0)<.012
            base=probe(locker,(front+.14,v_center,-.08),(front+.14,v_center,.085))
            assert base is not None and abs(support.z-base.z)<.012
            supports.append(abs(support.z-base.z))
            for tz in (.524,1.624):
                for y_shift in (-.067,.067):
                    v=v_center+y_shift
                    slot=probe(locker,(front-.10,v,tz),(front+.045,v,tz))
                    surface=probe(locker,(front-.10,v+.026,tz),(front+.045,v+.026,tz))
                    assert slot is not None and surface is not None,(key,v,tz,slot,surface)
                    recess=fr.dir*(frame.uv(slot.x,slot.y)[0]-frame.uv(surface.x,surface.y)[0])
                    assert .018<=recess<=.024,(key,recess)
                    depths.append(recess)
        beam=local(objects[key+"-cross-beam"])
        ends=[min(p[0] for p in beam),max(p[0] for p in beam)]
        assert abs(ends[0])<.015 and abs(ends[1]-fr.width)<.015,(key,ends)
        beam_top=max(p[2] for p in beam)
        ceiling=probe(slab,(fr.width/2,1.89,beam_top-.095),(fr.width/2,1.89,beam_top+.085))
        assert ceiling is not None and abs(ceiling.z-z0-beam_top)<.015,(key,ceiling,beam_top)
        lights=[]
        fan_separation=[]
        for i in (1,2):
            light=local(objects[key+f"-light-{i}"])
            fan=local(objects[key+f"-fan-{i}"])
            x=[p[0] for p in light]
            y=[p[1] for p in light]
            center=((max(x)+min(x))/2,(max(y)+min(y))/2)
            h=max(p[2] for p in light)
            span=(max(x)-min(x),max(y)-min(y))
            assert span[0]>.99 and span[1]<.12,(key,span)
            hit=probe(slab,(*center,h-.09),(*center,h+.08))
            assert hit is not None and abs(hit.z-z0-h)<.012,(key,hit,h)
            vy=(max(p[1] for p in fan)+min(p[1] for p in fan))/2
            space=abs(vy-center[1])
            assert space>.20
            lights.append({"across_room_span_m":span[0],"lengthwise_span_m":span[1],
                           "ceiling_connection_error_m":abs(hit.z-z0-h),"room_y_m":center[1]})
            fan_separation.append(space)
        boots=[]
        for bed in range(1,5):
            points=[p for p in local(objects[key+f"-bed-{bed}"]) if abs(p[2])<.003]
            # The ladder boot soles project farther into the aisle than the bed legs.
            tilt = 1. if bed<=2 else -1.
            edge=max(tilt*p[0] for p in points)
            edge_points=[p for p in points if abs(tilt*p[0]-edge)<.041]
            cutoff=(max(p[1] for p in edge_points)+min(p[1] for p in edge_points))/2
            groups=[[p for p in edge_points if (p[1]<=cutoff)==side] for side in (True,False)]
            assert all(group for group in groups),(key,bed)
            for group in groups:
                x=sum(p[0] for p in group)/len(group)
                y=sum(p[1] for p in group)/len(group)
                hit=probe(slab,(x,y,.072),(x,y,-.125))
                assert hit is not None and abs(hit.z-z0)<.012,(key,bed,hit)
                boots.append({"bed":bed,"local_xy_m":[x,y],"floor_error_m":abs(hit.z-z0)})
        left_boots=[p["local_xy_m"][0] for p in boots if p["bed"]<=2]
        right_boots=[p["local_xy_m"][0] for p in boots if p["bed"]>2]
        clear=min(right_boots)-max(left_boots)-.044
        assert clear>.60,(key,clear)
        reports.append({"room":key,"cabinet_recess_depths_m":depths,
                        "cabinet_plinth_contact_errors_m":supports,"light":lights,
                        "light_fan_center_line_separations_m":fan_separation,
                        "beam_ends_relative_to_room_x_m":ends,
                        "beam_ceiling_connection_error_m":abs(ceiling.z-z0-beam_top),
                        "ladder_boot_samples":boots,"clear_between_opposite_ladder_shoes_m":clear})
    assert len(reports)==42
    with blend.open("rb") as f:
        check=file_digest(f,"sha256").hexdigest()
    result={"passed":True,"saved_blend_sha256":check,"coverage":"four-bed suite built types",
            "four_bed_rooms_checked":len(reports),"rooms":reports}
    (root/"四人房梁灯柜梯保存复核.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf-8")
    print("42 four-bed suites independently checked")


if __name__=="__main__":
    audit(Path(sys.argv[sys.argv.index("--")+1]).resolve())

