"""Check one original fixture recovery in the editable file and in the packed local scene."""

from hashlib import sha256
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from original_fixture_inventory import CODES,digest,exported_cache,signed_source,write
from recovered_lights17 import CLOCK,MARK,REGISTRY,apply,indoor17,review
from original_fixture_inventory import read


def open_file(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    bpy.context.view_layer.update()
    return bpy.context.scene


def signature(scene):
    a=sha256()
    meshes=[o for o in sorted(scene.objects,key=lambda obj:obj.name) if o.type=="MESH" and not o.get(MARK)]
    for o in meshes:
        m=o.data
        value=[o.name,o.get("component_id"),o.get("part_id"),o.get("geometry_revision"),o.hide_render,
               sorted(c.name for c in o.users_collection),[s.material.name if s.material else None for s in o.material_slots]]
        a.update(repr(value).encode("utf8"))
        a.update(np.asarray(o.matrix_world).tobytes())
        for element,attr,count,kind in ((m.vertices,"co",3,np.float32),(m.loops,"vertex_index",1,np.int32),
                                       (m.polygons,"loop_start",1,np.int32),(m.polygons,"material_index",1,np.int32)):
            v=np.empty(len(element)*count,dtype=kind)
            element.foreach_get(attr,v)
            a.update(v.tobytes())
    return len(meshes),a.hexdigest()


def status(scene,code,phase,gate):
    scene[CLOCK]=phase
    scene[f"照明 · {code} 原灯使用"]=gate
    scene.update_tag()
    scene.frame_set(scene.frame_current)
    scene.view_layers[0].update()
    result=review(scene,code)
    total=sum(row["current_watts"] for row in result["registrations"])
    expected=sum(row["area_lights"]*row["watts_each_by_active_phase"][phase]*gate for row in result["registrations"])
    assert abs(total-expected)<.001,(code,phase,gate,total,expected)
    return {"stage":phase,"user_gate":gate,"total_watts":round(total,5),"records":result}


def check_empty(code):
    checked={}
    for label,path in (("editable",signed_source(code)),("packed",exported_cache(code))):
        scene=open_file(path)
        before=signature(scene)
        result=apply(scene,code)
        assert result["passed"] and not result["applicable"] and result["areas"]==0
        assert review(scene,code)==result and signature(scene)==before
        assert not any(o.get(MARK) for o in scene.objects)
        checked[label]={"library_sha256":digest(path),"original_meshes":before[0],"geometry_and_bindings":before[1]}
    write(HERE/(code+"-双库空项回读.json"),{"passed":True,"code":code,"entry_sha256":digest(HERE/"recovered_lights17.py"),
          "rules_sha256":digest(REGISTRY),"readback":checked,"registrations":0})
    print(code,"native and packed zero",flush=True)


def main(code):
    if code not in read(REGISTRY):
        check_empty(code)
        return
    native=signed_source(code)
    data=open_file(native)
    before=signature(data)
    data[indoor17.CAMERA_SWITCH]=0
    a=apply(data,code)
    assert a["passed"] and a["applicable"] and a["areas"]>0,a
    assert apply(data,code)==a and signature(data)==before
    packed=exported_cache(code)
    data=open_file(packed)
    packed_before=signature(data)
    data[indoor17.CAMERA_SWITCH]=0
    b=apply(data,code)
    if not b["passed"] or a["areas"]!=b["areas"]:
        raise AssertionError((a,b))
    identify=lambda r:[(x["component_id"],x["lens_faces"],x["area_lights"],
                        [y["source_face"] for y in x["source_checks"]]) for x in r["registrations"]]
    assert identify(a)==identify(b)
    assert apply(data,code)==b and signature(data)==packed_before
    bpy.context.preferences.filepaths.save_version=0
    temporary=HERE/(code+"-照明临时复开.blend")
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary),compress=True)
    stamp=digest(temporary)
    data=open_file(temporary)
    proofs=[status(data,code,p,gate) for p,gate in ((0,0),(0,1),(1,1),(2,1),(2,0))]
    assert signature(data)==packed_before
    data[indoor17.ROOM_FILTER]="another-room"
    withdrawal=apply(data,code)
    assert withdrawal["passed"] and withdrawal["areas"]==0
    write(HERE/(code+"-独立禁脚本回读.json"),{"passed":True,"code":code,"entry_sha256":digest(HERE/"recovered_lights17.py"),
         "rules_sha256":digest(HERE/"registered_fixtures.json"),"editable_source_sha256":digest(native),
         "packed_source_sha256":digest(packed),"original_editable_mesh_count":before[0],"original_packed_mesh_count":packed_before[0],
         "unchanged_editable_geometry_and_bindings":before[1],"unchanged_packed_geometry_and_bindings":packed_before[1],
         "reopened_sha256":stamp,"initial_ranges":b["registrations"],"native_driver_stages":proofs,
         "room_filter_excluded_all":withdrawal,"as_built_count_inferred":False})
    temporary.unlink()
    print(code,"native and packed",b["fixture_components"],b["areas"],[r["total_watts"] for r in proofs],flush=True)


if __name__=="__main__":
    inputs=sys.argv[sys.argv.index("--")+1:]
    if len(inputs)!=1 or inputs[0] not in CODES:
        raise SystemExit("Pass one registered building ID")
    main(inputs[0])
