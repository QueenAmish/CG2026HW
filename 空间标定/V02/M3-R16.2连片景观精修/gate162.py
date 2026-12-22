"""Re-open an integrated save. Recheck the three prior districts against original recipes."""
import bpy,sys,json,traceback
from pathlib import Path
import numpy as np
from hashlib import sha256
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
def stable(scene):
    h=sha256();n=0;counts={}
    for o in sorted(scene.objects,key=lambda o:o.name):
        if o.type!="MESH" or o.hide_render or key(o).startswith("R162/"):continue
        # Only explicit tree point or timber layers can change local geometry.
        if not len(o.data.polygons) or o.get("r162_wood_display"):continue
        if o.parent and (key(o).lower().endswith("wood") or key(o).lower().endswith("trunk")):continue
        me=o.data
        h.update(str((key(o),o.name,len(me.polygons),len(me.vertices))).encode())
        h.update(np.asarray(o.matrix_world,dtype='<f8').tobytes())
        for a,s,prop,dt in ((me.vertices,3,"co",'f'),(me.loops,1,'vertex_index','i')):
            x=np.empty(len(a)*s,dtype=dt);a.foreach_get(prop,x);h.update(x.tobytes())
        n+=1
        if o.get("part_id"):counts[str(o.get("part_id"))]=counts.get(str(o["part_id"]),0)+1
    return {"geometry_and_pose":h.hexdigest(),"meshes":n,"counts":counts}

def run():
    rooted="--rooted-white" in sys.argv
    white_test="--white" in sys.argv or rooted
    pre="--base" in sys.argv or white_test;source=BASE if pre else OUT
    stamp=digest(source)
    assert digest(BASE)==BASE_HASH
    if white_test:
        import site162
        base=site162.open_white()
        if rooted:
            moved=site162.adjust_roots(base)
            assert moved==read(CHECK/'整区结构与材质.json')['root']
    else:bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    scene=bpy.context.scene;scene.view_layers[0].update()
    by={o.get('component_id',o.name):o for o in scene.objects if o.type=="MESH" and not o.hide_render}
    receipt={"scene":stamp,"errors":[],"stable":stable(scene),"view":scene.camera.name}
    def check(title,fn):
        try:
            v=fn()
            if isinstance(v,dict) and v.get("passed")==False:raise AssertionError(v.get("faults"))
            receipt[title]=v;print(title,"OK",flush=True)
        except Exception as exc:
            receipt["errors"].append([title,str(exc)[:420]])
            print(title,"FAIL",traceback.format_exc()[-850:],flush=True)
    import base161
    if pre:
        original=road_source=scene
    else:
        import retained162
        original,road_source,receipt['scope_resolution']=retained162.retained(scene,stamp)
    check("lingnan",lambda:base161.audit(original))
    import preflight152 as north
    check("north",lambda:north.building_review(scene,by))
    import verify152 as lake
    check("lake_edges",lambda:lake.geometry_audit(scene,by,north.SiteSurface(scene),{}))
    check("lake_roads",lambda:lake.road_audit(scene,by))
    sys.path.insert(0,str(R14))
    import verify_sample_r14 as south
    changes=read(R14/"复核/装配记录.json")["stages"]
    check("stairs",lambda:south.geometry_stairs(scene,changes["building_touches"]))
    def routes():
        # Check the current walk surface against the typed design, without recomputing R13 history.
        bed=south.road.Roadbed(road_source)
        return south.check_routes(bed,bed)
    check("song_routes",routes)
    import yuanbei_link_r14 as link, north_apron_r14 as apron
    check("yuanbei",lambda:link.review_final(road_source))
    def gym_edges():
        # R14 pixel witnesses were measured at 1344x840. Camera.view_frame requires
        # a real Scene and the original still aspect; the film master is 16:9.
        prev=(scene.render.resolution_x,scene.render.resolution_y)
        try:
            scene.render.resolution_x=1344;scene.render.resolution_y=840
            report=apron.review_final(scene)
            report["reprojected_reference_px"]=[1344,840]
            report["saved_resolution"]=list(prev)
            return report
        finally:
            scene.render.resolution_x,scene.render.resolution_y=prev
    check("gym_edges",gym_edges)
    check("song_water",lambda:south.water_state(by["R10/LAKE/VOLUME"]))
    if not pre:
        white=read(CHECK/"白模跟随预审.json")
        assert white['passed'] and white['scene']==BASE_HASH
        assert white['stable']==receipt['stable'],(white["stable"]["meshes"],receipt["stable"]["meshes"])
    receipt["passed"]=not receipt["errors"]
    if white_test:receipt["white_patch"]=digest(site162.PATCH)
    f=CHECK/("接地白模预审.json" if white_test else "基线预审.json" if pre else "成品几何复查.json")
    if rooted:
        f=CHECK/"白模跟随预审.json"
        receipt["canopy_transfers"]=moved
        receipt["input_grade"]=digest(CHECK/"接地白模预审.json")
    # Some earlier reports use numpy scalars or Path values.
    f.write_text(json.dumps(receipt,ensure_ascii=False,indent=1,default=lambda x:x.tolist() if hasattr(x,"tolist") else str(x)),encoding="utf8")
    print("Passed",receipt["passed"],receipt["errors"],flush=True)
    assert receipt["passed"]
if __name__=="__main__":run()
