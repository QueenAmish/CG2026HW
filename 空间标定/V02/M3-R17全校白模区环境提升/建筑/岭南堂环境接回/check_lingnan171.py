"""Save and reopen the two local ground interfaces without loading the campus."""

import argparse
import json
from pathlib import Path
import sys

import bpy
import numpy as np


HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from capture_lingnan171 import BUILD, PUBLIC, REGIONS, STAGE, append, component, digest, members
from lingnan171 import PREFIX, apply, canopy_cast, cast, in_contact_domain, native, read, review
from terrain_lingnan171 import AXES, CENTER, GROUND, OCTAGON, ORIGIN, OUTER, ROAD, WATER, mouth, world_uv


OUT = HERE / "复验"


def round_value(z):
    return round(z,6) if z is not None else None


def scope(source):
    land = members("public",REGIONS.values())
    land = {name for name in land if "·" in name or "地" in name or "路" in name or "水" in name}
    objects = append(source,land.__contains__)
    wanted = members("building",REGIONS.values())
    building = append(BUILD,wanted.__contains__)
    return bpy.context.scene, objects, building


def point_proof_scene(scene):
    placement = STAGE / "园林/接地复筛/ground_surface_eligibility.npz"
    with np.load(placement) as arrays:
        positions = arrays["xyz"][arrays["valid"]]
    xmin, ymin, xmax, ymax = 99.,320.,147.,429.
    inside = positions[(positions[:,0]>xmin)&(positions[:,0]<xmax)&(positions[:,1]>ymin)&(positions[:,1]<ymax)]
    ground = [p.tolist() for p in inside if in_contact_domain(p[:2])]
    trees = [r["root_m"] for r in read(HERE/"读取/南庭砖板与树位.json")["trees"]]
    for name,role,xyz in (("岭南堂实际场地点样本","ground_point_instances",ground),
                          ("岭南堂实际树脚样本","tree_point_instances",trees)):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(xyz,[],[])
        o = bpy.data.objects.new(name,mesh)
        o["r17_garden_role"] = role
        scene.collection.objects.link(o)
    scene.view_layers[0].update()
    return {"ground_source":digest(placement),"accepted_ground_points_in_areas":len(ground),
            "current_tree_roots":len(trees)}


def route_stations():
    yard = read(HERE/"读取/南庭砖板与树位.json")["accepted_source_route"]
    line = np.array(yard["xy"])
    south = list(np.column_stack((np.linspace(125.59,127.27,43),np.linspace(378.30,383.35,43))))
    for a,b in zip(line[:-1],line[1:]):
        south.extend(a+(b-a)*t for t in np.linspace(0.,1.,max(8,int(np.linalg.norm(b-a)/.11))))
    north = [world_uv(u,v) for u in (-2.15,0.,2.15) for v in np.linspace(16.95,24.63,121)]
    outer_n = [world_uv(u,v) for u in np.linspace(-8.10,8.05,61) for v in (16.80,23.55,24.85,25.1)]
    outer_s = [CENTER+(p-CENTER)*scale for p in [*OCTAGON,*((OCTAGON+np.roll(OCTAGON,-1,axis=0))/2)]
               for scale in (OUTER+.06,OUTER+.115,OUTER+.25)]
    shore = [CENTER+(a*(1-t)+b*t-CENTER)*rho
             for a,b in zip(OCTAGON,np.roll(OCTAGON,-1,axis=0))
             for t in np.linspace(.035,.965,14) for rho in (1.003,1.046,1.12,1.23,1.325,OUTER+.006)]
    return {"north_routes":north,"south_route":south,"fountain_shore":shore,
            "outside_north":outer_n,"outside_fountain":outer_s}


def mesh_signatures(objs):
    import hashlib
    result = {}
    for o in objs:
        m = o.data
        a = np.empty(len(m.vertices)*3,np.float32)
        b = np.empty(len(m.loops),np.int32)
        m.vertices.foreach_get("co",a)
        m.loops.foreach_get("vertex_index",b)
        h = hashlib.sha256(a.tobytes()+b.tobytes()+np.asarray(o.matrix_world).tobytes()).hexdigest()
        result[component(o)] = h
    return result


def before(scene, station):
    ground = native(scene)
    typed = (ground[GROUND],ground[ROAD])
    return {k:[round_value(canopy_cast(typed,p)) for p in r] for k,r in station.items()}


def check(scene, station, baseline):
    out = review(scene)
    got = before(scene,station)
    parts = {component(o):o for o in scene.objects if o.type=="MESH"}
    ground = [parts[GROUND],parts[ROAD]]
    north = [parts[PREFIX+"north/curved-steps"],parts["site.stair.N/limestone"],*ground]
    south = [parts[PREFIX+"south/brick"],parts[PREFIX+"south/edge"],parts["site.stair.S/limestone"],*ground]
    sample_n = [round_value(canopy_cast(north,p)) for p in station["north_routes"]]
    sample_s = [round_value(canopy_cast(south,p)) for p in station["south_route"]]
    deltas = []
    missing = []
    for key in ("outside_north","outside_fountain"):
        for x,y,p in zip(baseline[key],got[key],station[key],strict=True):
            if x is not None and y is not None:
                deltas.append(abs(x-y))
            elif x != y:
                missing.append(np.asarray(p).tolist())
    north_path = np.asarray([s for s in sample_n if s is not None]).reshape(3,-1) if all(s is not None for s in sample_n) else np.zeros((1,2))
    span = float(np.max(np.abs(np.diff(north_path,axis=1))))
    stable = all(s is not None for s in sample_n+sample_s+got["fountain_shore"]) and not missing
    out.update(
        passed=out["passed"] and stable and span<.158 and max(deltas,default=0.0)<.00015,
        route_sample_counts={"north":len(sample_n),"south":len(sample_s),"fountain_side_seams":len(got["fountain_shore"])},
        missing_route_footing={"north":sample_n.count(None),"south":sample_s.count(None),
                               "fountain_side":got["fountain_shore"].count(None)},
        maximum_north_adjacent_rise_m=round(span,6), outside_control_hits=len(deltas),
        outside_control_maximum_delta_m=round(max(deltas,default=0.),7), outside_new_misses=missing,
    )
    # 161/038 crowns and protection coordinates are independent of display mesh order.
    trees = read(HERE/"读取/南庭砖板与树位.json")["trees"]
    out["retained_root_support"] = [{"id":r["id"],"before_tree_anchor_z_m":r["root_m"][2],
                                    "after_top_ground_z_m":round_value(canopy_cast(ground,r["root_m"][:2]))}
                                   for r in trees]
    return out


def run(source, plants=False):
    OUT.mkdir(exist_ok=True)
    public = PUBLIC if source=="canonical" else STAGE/"实景精修/装配/南校园地表与景观.blend"
    s, land, building = scope(public)
    print("scope",source,len(land),len(building),flush=True)
    oldsig = mesh_signatures(building)
    steps = route_stations()
    initial = before(s,steps)
    point_source = point_proof_scene(s) if plants else None
    print("pre-verified existing contacts",flush=True)
    result = apply(s)
    print("installed",source, result["passed"],result["mesh_operations"],flush=True)
    saved = OUT/(source+"-临时接合.blend")
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(saved),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(saved),load_ui=False,use_scripts=False)
    s = bpy.context.scene
    check_saved = check(s,steps,initial)
    assert apply(s)==review(s)
    restored = mesh_signatures([o for o in s.objects if component(o) in oldsig])
    passed = check_saved["passed"] and oldsig == restored
    if plants:
        vegetation = result["tree_and_groundcover"]
        passed = passed and not vegetation["woody_conflicts"] and not vegetation["roots_no_ground"]
    report = {"passed":passed,"input":source,"canonical_ground_source_sha256":digest(public),
              "source_building_sha256":digest(BUILD),"original_building_meshes_consistent":oldsig==restored,
              "installer_sha256":digest(HERE/"lingnan171.py"),"terrain_code_sha256":digest(HERE/"terrain_lingnan171.py"),
              "apply":result,"reopened":check_saved,"active_point_sample":point_source}
    (OUT/(source+("-植被" if plants else "")+"-接合保存回读.json")).write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    print("reopened",source,report["passed"],check_saved["missing_route_footing"],check_saved["maximum_north_adjacent_rise_m"],
          check_saved["outside_control_maximum_delta_m"],flush=True)
    if report["passed"]:
        saved.unlink()
    else:
        raise ValueError(f"{source} 接合局部需复查")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--source",required=True,choices=("canonical","derived"))
    cli.add_argument("--plants",action="store_true")
    args = cli.parse_args(sys.argv[sys.argv.index("--")+1:])
    run(args.source,args.plants)
