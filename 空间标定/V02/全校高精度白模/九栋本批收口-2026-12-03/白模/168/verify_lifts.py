"""Measure shaft, jamb and car clearances directly from the saved mesh."""

import argparse
import json
import sys
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree


class Measurement:
    def __init__(self, root):
        self.manifest=json.loads((root/"model.json").read_text(encoding="utf8"))
        bpy.ops.wm.open_mainfile(filepath=str(root/"model.blend"),load_ui=False)
        frame=self.manifest["reconstruction_frame"]
        self.origin=Vector((*frame["origin_xy"],0))
        self.u=Vector((*frame["u"],0))
        self.v=Vector((*frame["v"],0))
        self.z=Vector((0,0,1))
        self.mesh={ob["component_id"]:ob for ob in bpy.data.collections["Campus_Model"].all_objects if ob.type=="MESH"}

    def surface(self, name):
        ob=self.mesh[name]
        matrix=ob.matrix_world
        return BVHTree.FromPolygons([matrix @ vertex.co for vertex in ob.data.vertices],
            [tuple(face.vertices) for face in ob.data.polygons])

    def span(self, tree, center, axis, opposite_tree=None):
        x,y,z=center
        start=self.origin+x*self.u+y*self.v+z*self.z
        a=tree.ray_cast(start,axis,4)[0]
        b=(opposite_tree if opposite_tree is not None else tree).ray_cast(start,-axis,4)[0]
        assert a is not None and b is not None,(center,axis)
        return (a-b).length


def cabin_clearances(m, side, center):
    z = m.manifest["levels"][0]["floor_z_m"]
    prefix = f"L1_{side}_lift"
    car = m.surface(prefix + "_stationed_cabin_floor_panel_ceiling_and_rail")
    finish_id = prefix + "_cabin_artificial_marble_finish"
    finish = m.surface(finish_id) if finish_id in m.mesh else car
    spots = {
        "plain_ceiling": (center, 14.56), "lamp_center": (center, 14.045),
        "lamp_left": (center - .30, 14.02), "lamp_right": (center + .30, 14.07),
    }
    return {key: m.span(car, (x, y, z + 1.24), m.z, finish) for key, (x, y) in spots.items()}


def verify(root):
    m=Measurement(root)
    details=[]
    for side,c in (("west",21.33),("east",48.65)):
        for index,level in enumerate(m.manifest["levels"],1):
            prefix=f"L{index}_{side}_lift"
            z=level["floor_z_m"]
            shaft=m.surface(prefix+"_concrete_shaft_walls")
            frame=m.surface(prefix+"_closed_landing_leaves_jambs_and_sill")
            width=m.span(shaft,(c,14.29,z+1.24),m.u)
            depth=m.span(shaft,(c+.82,14.29,z+1.24),m.v)
            jamb=m.span(frame,(c,13.043,z+1.15),m.u)
            assert abs(width-2.20)<.002 and abs(depth-2.20)<.002
            assert abs(jamb-.90)<.002
            details.append({"side":side,"level":level["id"],"shaft_clear_width_m":width,"shaft_clear_depth_m":depth,
                            "landing_frame_clear_width_when_leaves_open_m":jamb})
        clearances = cabin_clearances(m, side, c)
        minimum = min(clearances.values())
        assert minimum >= 2.33, (side, clearances)
        level_one = next(row for row in details if row["side"] == side and row["level"] == "L1")
        level_one["cabin_clear_height_m"] = minimum
        level_one["cabin_clear_heights_by_location_m"] = clearances
    return {"passed":True,"scope":"engineering_readback_not_elevator_construction_approval",
            "stops_checked":len(details),"lift_reference":m.manifest["lift_reference"],"measurements":details}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("root",type=Path)
    p.add_argument("output",type=Path)
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    a.output.write_text(json.dumps(verify(a.root.resolve()),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
