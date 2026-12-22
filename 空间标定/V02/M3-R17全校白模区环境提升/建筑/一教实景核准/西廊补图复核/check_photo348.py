"""Reopen the photographic west-porch amendment and verify its bearing and kept stairs."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent)]
from audit348 import SOURCE, cid, sha
from check348 import contacts, open_file, signature
from probe_photo348 import local
from west_photo348 import BALCONY_V, BALCONY_Z, CODE, KEY, N, PREFIX, apply, review, xyz


def down(obj, u, v, z=25.):
    inv = obj.matrix_world.inverted()
    ok,where,_,_ = obj.ray_cast(inv@Vector(xyz(u,v,z)),inv.to_3x3()@Vector((0.,0.,-1.)),distance=12.)
    return (obj.matrix_world@where).z if ok else None


def bearing_checks(scene):
    slab = next(obj for obj in scene.objects if cid(obj)=="L3_west_portico_bearing_slab")
    start,end = BALCONY_V
    support = []
    for i in range(N+1):
        at = start+(end-start)*i/N
        z = down(slab,1.067,at,22.3)
        assert z is not None and abs(z-BALCONY_Z)<.01,(i,at,z)
        support.append({"post":i,"local_u_v":[1.067,round(at,6)],"saved_slab_support_z_m":round(z,6),
                        "post_lower_z_m":round(BALCONY_Z-.012,6),"embed_m":round(z-(BALCONY_Z-.012),6)})
    return support


def closed_meshes(scene):
    result = []
    for obj in scene.objects:
        if not cid(obj).startswith(PREFIX):
            continue
        edges = Counter(key for poly in obj.data.polygons for key in poly.edge_keys)
        assert all(num==2 for num in edges.values()),cid(obj)
        assert all(p.area>1e-9 for p in obj.data.polygons),cid(obj)
        result.append({"id":cid(obj),"vertices":len(obj.data.vertices),"faces":len(obj.data.polygons)})
    return sorted(result,key=lambda row:row["id"])


def cut(scene, v, include_new):
    marks = ("west_open_rectangular_portico_colonnade","west_portico_reinforced_soffit_and_header",
             "L3_west_low_310_311_312_front_","L2_west_portico_bearing_slab","L3_west_portico_bearing_slab",
             "west_gate_stone_risers_and_bearing_landing","west_lightwell_stair","west_annex_stair")
    lines = []
    for obj in scene.objects:
        key = cid(obj)
        fresh = key.startswith(PREFIX)
        if obj.type!="MESH" or fresh and not include_new or not fresh and not any(t in key for t in marks):
            continue
        coordinates = [local(obj.matrix_world@vert.co) for vert in obj.data.vertices]
        for poly in obj.data.polygons:
            chain = [coordinates[i] for i in poly.vertices]
            intersections = []
            for a,b in zip(chain,chain[1:]+chain[:1]):
                if ((a.y<=v<b.y) or (b.y<=v<a.y)) and abs(a.y-b.y)>1e-7:
                    hit = a.lerp(b,(v-a.y)/(b.y-a.y))
                    intersections.append([round(hit.x,5),round(hit.z,5)])
            for r,s in zip(intersections[0::2],intersections[1::2]):
                if r!=s and min(r[0],s[0])<=14.4:
                    lines.append({"id":key,"new":fresh,"endpoints":[r,s]})
    return lines


def write_section(path, sections):
    scale = 34.
    linework = ['<svg xmlns="http://www.w3.org/2000/svg" width="1340" height="670" viewBox="0 0 1340 670">',
                '<rect width="1340" height="670" fill="#fbfaf7"/>',
                '<text x="44" y="47" font-family="sans-serif" font-size="26" fill="#17362b">348 西廊 · 保存网格横剖面</text>']
    for col,(title,entries) in enumerate(sections):
        unit_x = 66+col*666
        def opt(q):
            return unit_x+(q[0]+2.)*scale,508-(q[1]-17.)*scale
        linework.append(f'<text x="{unit_x}" y="92" font-family="sans-serif" font-size="19" fill="#17362b">{title}</text>')
        linework.append(f'<path d="M{unit_x} 112V612H{unit_x+570}" stroke="#a7a79e" fill="none"/>')
        for z in (17.77,20.53,21.09,22.06):
            _,y = opt((0,z))
            linework.append(f'<path d="M{unit_x} {y:.2f}H{unit_x+570}" stroke="#d4d3c8" stroke-dasharray="4 4"/>')
            linework.append(f'<text x="{unit_x+8}" y="{y-6:.2f}" font-family="monospace" font-size="12">{z:.2f} m</text>')
        clip = f'section{col}'
        linework.append(f'<clipPath id="{clip}"><rect x="{unit_x}" y="109" width="570" height="504"/></clipPath>')
        linework.append(f'<g clip-path="url(#{clip})">')
        for item in entries:
            a,b = (opt(point) for point in item["endpoints"])
            color = "#9a4f3f" if item["new"] else "#474944"
            weight = 2.5 if item["new"] else 1.05
            linework.append(f'<path d="M{a[0]:.2f} {a[1]:.2f}L{b[0]:.2f} {b[1]:.2f}" stroke="{color}" stroke-width="{weight}"/>')
        linework.append('</g>')
    linework.extend(['<text x="66" y="650" font-family="sans-serif" font-size="16" fill="#474944">西在左，东在右 · u / z 采用 V01 米制与 EGM2008</text>',
                     '<text x="724" y="650" font-family="sans-serif" font-size="16" fill="#9a4f3f">红线为可撤回的栏板和柱面补件</text>', '</svg>'])
    path.write_text("\n".join(linework)+"\n",encoding="utf8")


def main():
    scene = open_file(SOURCE)
    source_hash = sha(SOURCE)
    before = signature(scene)
    original_controls = contacts(scene)
    v = 16.152
    before_lines = cut(scene,v,False)
    first = apply(scene,CODE)
    if not first["passed"]:
        raise AssertionError(first)
    assert apply(scene,CODE)==first
    temporary = HERE/"照片核准-独立回读暂存.blend"
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(temporary),compress=True)
    temp_sha = sha(temporary)
    scene = open_file(temporary)
    reopened = review(scene,CODE)
    assert reopened == first
    after = signature(scene)
    assert all(after[k]==h for k,h in before.items()) and len(after)-len(before)==reopened["editable_pieces"]
    assert contacts(scene)==original_controls and sha(SOURCE)==source_hash
    bearing = bearing_checks(scene)
    closed = closed_meshes(scene)
    after_lines = cut(scene,v,True)
    images = {node.image.filepath for m in bpy.data.materials if m.get(KEY)
              for node in m.node_tree.nodes if node.type=="TEX_IMAGE" and node.image and not node.image.packed_file}
    assert not images and len(bearing)==13 and len(closed)==54
    write_section(HERE/"西廊门阶和栏板剖面.svg",[("原签名 · v = 16.152 m",before_lines),("补图后 · v = 16.152 m",after_lines)])
    out = {"passed":True,"source_sha256":source_hash,"entry_sha256":sha(HERE/"west_photo348.py"),
           "independently_reopened_sha256":temp_sha,"original_saved_meshes":len(before),
           "original_geometry_sha256":sha256(json.dumps(before,sort_keys=True).encode()).hexdigest(),
           "original_controls":original_controls,"bearing_checks":bearing,"closed_incremental_meshes":closed,
           "actual_cut_before":before_lines,"actual_cut_after":after_lines,"new_external_images":sorted(images),
           "reopened":reopened}
    (HERE/"保存重开与实际支承.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n",encoding="utf8")
    temporary.unlink()
    print("348 proof",len(before),len(closed),len(bearing),temp_sha,flush=True)


if __name__=="__main__":
    main()
