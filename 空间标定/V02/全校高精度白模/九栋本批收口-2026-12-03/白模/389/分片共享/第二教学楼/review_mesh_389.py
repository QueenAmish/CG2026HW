"""Measure 389-specific features independently from the reopened saved meshes."""

import argparse
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout_389 import COURT_GRADE, Frame, GROUND, MAIN_ROOF, UPPER_ROOF, floor_z, room_by_number
from plan_389 import WEST_CLAD_FRONT, WEST_ENTRY_V, WEST_WALL, u, v, xy


REQUIRED = {
    "L1-106-seat-pads", "L1-106-seat-backs", "L1-106-chair-mounts", "L1-106-106-upholstered-side-panels",
    "L1-106-front-platform", "L1-106-tier-nosings", "L1-106-downlight-lenses", "L1-106-teacher-console-front",
    "L2-213-group-screens", "L2-213-wall-interactive-panel", "L3-305-drawing-boards",
    "L3-305-drawing-hardware", "L3-305-stool-frames", "L7-720-table-top",
    "L4-405-meeting-window-curtains", "L4-405-cabinet-glazing", "L5-506-meeting-microphones",
    "L1-102-board-tracks", "L1-102-seat-backs", "L1-102-electronic-sign",
    "L1-NWC-washbasins", "L1-NWC-wc-bowls", "L1-LOBBY-coffer",
    "SITE-west-canopy", "SITE-west-canopy-footings", "SITE-west-approach-decks",
    "L1-west-portal-open-doors", "L3-west-plaza-wing-screen-fins", "L3-west-portal-sunhoods",
    "R-duct-supports", "R-roof-flues", "R-west-crown",
    *(f"L{i}-main-stair-steps" for i in range(1,7)),
}


def snapshot(folder):
    bpy.ops.wm.open_mainfile(filepath=str(folder / "model.blend"), load_ui=False)
    return {obj["component_id"]: obj for obj in bpy.data.collections["Campus_Model"].all_objects}


def check_features(items):
    missing = sorted(REQUIRED - items.keys())
    assert not missing, f"Components missing in saved mesh: {', '.join(missing)}"
    assert all(items[name].type == "MESH" and len(items[name].data.polygons) > 3 for name in REQUIRED)


def surface(objects):
    vertices, polys = [], []
    for obj in objects:
        start=len(vertices)
        vertices.extend(obj.matrix_world @ v.co for v in obj.data.vertices)
        polys.extend([start+i for i in face.vertices] for face in obj.data.polygons)
    return BVHTree.FromPolygons(vertices, polys)


def extent(obj):
    frame=Frame()
    vertices=[]
    for v in obj.data.vertices:
        p=obj.matrix_world@v.co
        vertices.append((*frame.uv(p.x,p.y),p.z))
    return [[round(min(p[i] for p in vertices),5), round(max(p[i] for p in vertices),5)] for i in range(3)]


def bvh_probe(tree, location, delta, limit):
    frame=Frame()
    step=Vector((*frame.xy(*delta[:2]),delta[2]))-Vector((*frame.xy(0,0),0))
    point,_,_,travel=tree.ray_cast(Vector(frame.xyz(location)), step.normalized(), limit)
    return point,travel


def connected_shells(obj):
    m=obj.data
    links=[[] for _ in m.vertices]
    for e in m.edges:
        a,b=e.vertices
        links[a].append(b)
        links[b].append(a)
    seen=set()
    for i in range(len(links)):
        if i in seen:
            continue
        search=[i]
        seen.add(i)
        found=[]
        while search:
            node=search.pop()
            found.append(obj.matrix_world @ m.vertices[node].co)
            for other in links[node]:
                if other not in seen:
                    seen.add(other)
                    search.append(other)
        yield found


def profile(items):
    roles=Counter(obj.get("role") for obj in items.values())
    return {"components":len(items),"vertices":sum(len(o.data.vertices) for o in items.values()),
            "editable_faces":sum(len(o.data.polygons) for o in items.values()), "roles":dict(roles),
            "room_surface_components":{key:len([o for o in items.values() if o.get("room_id")==key])
                for key in ("L1-106","L1-102","L2-213","L3-305","L4-405","L5-506","L7-720")}}


def seat_review(items,model):
    supports=surface(o for o in items.values() if o.get("role")=="floor" and o.get("walk_role")=="support")
    seats=0
    max_error=0.
    targeted={}
    target_ids={"L1-102","L1-106","L1-117","L2-213","L3-305","L3-307","L4-414","L4-405","L5-506","L6-631","L7-720"}
    mechanical, expected_mechanical=0,0
    offsets=(0.,.028,-.028,.060,-.060,.098,-.098,.133,-.133,.165,-.165,.194,-.194,.219,-.219)
    for room in model["rooms"]:
        expected=room.get("seat_count_model")
        if not expected:
            continue
        key=room["id"]
        pads=items[f"{key}-seat-pads"]
        mount=f"{key}-{'stool-frames' if room['use']=='drawing' else 'chair-frames'}"
        mechanics=surface([items[mount]]) if key in target_ids else None
        heights=[]
        for shell in connected_shells(pads):
            assert len(shell) >= 32, (key,len(shell))
            z1=max(p.z for p in shell)
            z0=min(p.z for p in shell)
            assert abs((z1-z0)-.062)<.001, (key,z1,z0)
            center=sum(shell,Vector())/len(shell)
            top_to_surface=.477 if room["use"] in {"lecture","lecture_tiered","meeting"} else .459
            grade=z1-top_to_surface
            hit,_,_,_=supports.ray_cast(Vector((center.x,center.y,grade+.060)), Vector((0,0,-1)),.13)
            assert hit is not None, (key,center)
            max_error=max(max_error,abs(hit.z-grade))
            heights.append(round(hit.z,3))
            if mechanics:
                expected_mechanical+=1
                supported=any(mechanics.ray_cast(Vector((center.x+dx,center.y+dy,z0+.012)),
                                                 Vector((0,0,-1)),.054)[0] is not None
                              for dx in offsets for dy in offsets)
                assert supported,(key, tuple(center), "No chair carrier close to the cushion underside")
                mechanical+=supported
            seats+=1
        assert len(heights)==expected,(key,len(heights),expected)
        if key in target_ids:
            targeted[key]={"mesh_seats":len(heights),"support_elevations_m":sorted(set(heights)),
                           "documented_capacity":room.get("seat_count_documented")}
    assert max_error<.008,max_error
    assert len(targeted["L1-106"]["support_elevations_m"])==12
    return {"seat_pan_count_total":seats,"seat_surface_support_max_m":round(max_error,6),
            "mechanical_carrier_hit_samples":mechanical,"mechanical_carrier_checks":expected_mechanical,
            "targeted_rooms":targeted}


def envelope_review(items):
    court=surface([items["SITE-graded-surface"]])
    roof=surface(o for o in items.values() if o.get("role") in {"roof","floor","canopy"})
    clear=[]
    for x in (860,1000,1150):
        for y in (545,635,710):
            u0,v0=xy(x,y)
            p=(u0,v0,GROUND+.11)
            assert bvh_probe(roof,p,(0,0,1),42.)[0] is None,p
            hit,_=bvh_probe(court,p,(0,0,-1),2.)
            assert hit and abs(hit.z-COURT_GRADE)<.008,p
            clear.append([round(u0,3),round(v0,3),round(hit.z,3)])
    window=items["L3-west-portal-glazing"]
    example = next(verts for verts in connected_shells(window) if len(verts)==8)
    center = sum(example,Vector()) / len(example)
    frame=Frame()
    _,along=frame.uv(center.x,center.y)
    point=(WEST_WALL-.55,along,center.z)
    wall=surface([items["L3-west-portal-wall"]])
    glass=surface([window])
    assert bvh_probe(wall,point,(1,0,0),.97)[0] is None, "west window has no real opening"
    hit,dist=bvh_probe(glass,point,(1,0,0),.97)
    assert hit is not None
    inset=dist-.55
    assert .14<inset<.33,inset
    door=surface([items[f"L1-west-portal-{key}"] for key in
                  ('wall','window-frames','open-doors','door-pulls','glazing')])
    center_rays=0
    for along in (WEST_ENTRY_V-.68,WEST_ENTRY_V,WEST_ENTRY_V+.68):
        start=(WEST_WALL-2.1,along,GROUND+1.26)
        assert bvh_probe(door,start,(1,0,0),3.1)[0] is None, "west door is obstructed"
        center_rays+=1
    for y0 in (WEST_ENTRY_V-2.08,WEST_ENTRY_V+2.08):
        hit,_=bvh_probe(door,(WEST_WALL-1.1,y0,GROUND+1.67),(1,0,0),2.27)
        assert hit is not None,"door sidelight missing"
    canopy=extent(items["SITE-west-canopy"])
    cheeks=surface([items["SITE-west-canopy"]])
    footings=surface([items["SITE-west-canopy-footings"]])
    heels=[]
    for y0 in (v(819),v(525)):
        x=WEST_CLAD_FRONT+.49
        grade,_=bvh_probe(court,(x,y0,GROUND+.44),(0,0,-1),3.)
        local_joint=v(819) if y0 < WEST_ENTRY_V else v(525)
        # At the foot of each end wall there must be the solid heel, and at its top the stone soffit.
        face,_=bvh_probe(cheeks,(x-.61,local_joint,GROUND+1.20),(1,0,0),.94)
        base,_=bvh_probe(footings,(x,y0,GROUND+.10),(0,0,-1),1.80)
        assert face is not None and base is not None and grade is not None,(x,y0,face,base,grade)
        assert abs(base.z-grade.z) < .030,(base.z,grade.z)
        heels.append({"site_z_m":round(grade.z,3),"footing_top_z_m":round(base.z,3)})
    fins=extent(items["L3-west-plaza-wing-screen-fins"])
    hood=extent(items["L3-west-portal-sunhoods"])
    projection=fins[1][1]-v(864)
    assert .43<projection<.63,fins
    assert .18 < WEST_WALL-hood[0][0] < .35,hood
    feet=[]
    for u0,v0,deck in [(45.1-.72,15.6,MAIN_ROOF),(67.3+.72,50.8,MAIN_ROOF),(32.7-.72,59.9,UPPER_ROOF)]:
        hit,_=bvh_probe(roof,(u0,v0,deck+.095),(0,0,-1),.18)
        assert hit and abs(hit.z-deck)<.009,(u0,v0,deck,hit)
        feet.append(round(hit.z,3))
    observed_rooms={}
    for lev,code in ((1,106),(2,213),(3,305),(3,307)):
        r=room_by_number(lev,code)
        anchor=extent(items[f"L{lev}-{code}-walls"])
        assert r.width>10. and r.depth>4.,(r,anchor)
        observed_rooms[str(code)]={"level":lev,"drawing_dimensions_m":[round(r.width,3),round(r.depth,3)],
                                   "wall_mesh_local_bounds":anchor}
    return {"court_void_stations":clear,"west_window_glazing_recess_m":round(inset,3),
            "west_portal_clear_rays":center_rays,"west_portal_sidelight_rays":2,
            "west_wing_louver_projection_m":round(projection,3),"west_entry_hood_projection_m":round(WEST_WALL-hood[0][0],3),
            "west_entrance_contact_levels_m":heels,"canopy_size_m":[round(b-a,3) for a,b in canopy],
            "roof_equipment_deck_contacts_m":feet,"plan_room_mesh_controls":observed_rooms}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--baseline",type=Path)
    opts = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    folder=opts.folder.resolve()
    initial=profile(snapshot(opts.baseline.resolve())) if opts.baseline else None
    items=snapshot(folder)
    check_features(items)
    model=json.loads((folder/"model.json").read_text(encoding="utf-8"))
    focused=seat_review(items,model)|envelope_review(items)
    with (folder/"model.blend").open("rb") as stream:
        digest=hashlib.file_digest(stream,"sha256").hexdigest()
    ceiling_lenses=sum(1 for _ in connected_shells(items["L1-106-downlight-lenses"]))
    assert ceiling_lenses==50,ceiling_lenses
    data={"passed":True,"106_ceiling_light_count":ceiling_lenses,"saved_sha256":digest,**focused,"room_count":len(model["rooms"]),"saved_mesh":profile(items)}
    if initial is not None:
        data["baseline_mesh"]=initial
    (folder/"室内与中庭专项自检.json").write_text(json.dumps(data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(data,ensure_ascii=False))


if __name__ == "__main__":
    main()
