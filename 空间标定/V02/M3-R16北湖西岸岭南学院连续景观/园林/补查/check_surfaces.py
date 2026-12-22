"""Measure exposed surfaces using the readback tied to the R16 saved file."""

from collections import Counter
from hashlib import file_digest
import json
from pathlib import Path
import sys

import numpy as np
from shapely.geometry import LineString,box,shape


HERE=Path(__file__).resolve().parent
R16=HERE.parents[1]
V02=R16.parent
WORK=R16/"工作"
ROADS=R16/"道路/道路原地表与冻结路网断面.json"
FROZEN=V02/"M3-核心区步行接合R09/冻结空间索引.json"
WHITE=R16/"北湖西侧岭南学院_连续白模R16.blend"
sys.path.insert(0,str(V02/"M3-松园湖白模复核R11/道路"))
from audit_ground import Mesh


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha(path):
    with path.open("rb") as source:
        return file_digest(source,"sha256").hexdigest()


def read_mesh():
    info=read(WORK/"同坐标支承索引.json")
    digest=sha(WHITE)
    assert info["source"]==digest, "Surface archive is for a different scene fingerprint."
    assert read(HERE/"保存件小品与地表回读.json")["sha256"]==digest
    triangles=[]
    code=[]
    owners=[]
    materials=[]
    strings=[]
    window=box(43,330,155,494)
    with np.load(WORK/"同坐标支承.npz") as file:
        for i,row in enumerate(info["surfaces"]):
            token=row["token"]
            tri=file[token]
            lo,hi=tri[:,:,:2].min(axis=1),tri[:,:,:2].max(axis=1)
            x0,y0,x1,y1=window.bounds
            keep=(lo[:,0]<x1)&(hi[:,0]>x0)&(lo[:,1]<y1)&(hi[:,1]>y0)
            if not keep.any():
                continue
            face_count=int(np.count_nonzero(keep))
            triangles.append(tri[keep])
            code.append(file[token+"_code"][keep] if token+"_code" in file else np.full(face_count,-1))
            owners.append(np.full(face_count,i))
            slot=np.asarray(row["slots"] or [""])
            idx=file[token+"_m"][keep]
            materials.append(np.where(idx<len(slot),idx,0)+len(strings))
            strings.extend(slot.tolist())
    mesh=Mesh(np.concatenate(triangles))
    return mesh,np.concatenate(code),np.concatenate(owners),np.concatenate(materials),strings,info["surfaces"],digest


def station_set(line, spacing=.5, side=.7):
    distance=np.linspace(0,line.length,np.ceil(line.length/spacing).astype(int)+1)
    values=[]
    for d in distance:
        centre=np.asarray(line.interpolate(d).coords[0])
        near=np.asarray(line.interpolate(max(0.,d-.15)).coords[0])
        far=np.asarray(line.interpolate(min(line.length,d+.15)).coords[0])
        heading=(far-near)/np.linalg.norm(far-near)
        across=heading[::-1]*[-1,1]
        values.append(centre+np.asarray([0.,-side,side])[:,None]*across)
    return np.asarray(values)


def test_group(mesh_data, points):
    mesh, codes, owners, materials, strings, surfaces,_=mesh_data
    flat=np.asarray(points).reshape(-1,2)
    z,idx=mesh.sample(flat)
    result=[]
    for q,h,j in zip(flat,z,idx,strict=True):
        if j<0:
            result.append({"xy_m":q.tolist(),"z_m":None,"owner":None,"source_surface_code":None,"material":None})
        else:
            result.append({"xy_m":q.tolist(),"z_m":round(float(h),5),"owner":surfaces[owners[j]]["k"],
                           "source_surface_code":int(codes[j]) if codes[j]>=0 else None,
                           "material":strings[materials[j]] or None})
    return result


def count_rows(rows):
    owner=Counter(r["owner"] for r in rows)
    codes=Counter(str(r["source_surface_code"]) for r in rows)
    materials=Counter(str(r["material"]) for r in rows)
    z=[r["z_m"] for r in rows if r["z_m"] is not None]
    return {"points":len(rows),"supported":len(z),"surface_owners":owner,"source_surface_codes":codes,
            "material_slots":materials,"range_z_m":[min(z),max(z)]}


def probe_lines(mesh_data):
    roads={row["id"]:shape(row["geometry_local"]) for row in read(ROADS)["inventory"]}
    references={
        "伍沾德西校道":(roads["way/301016500/1"].intersection(box(43,438,75,492)),.85),
        "伍沾德西门横接":(LineString([(60.9,465.9),(65.5,466.9),(70.6,468.7)]),.67),
        "岭南堂南纵向铺面":(LineString([(118.7,354.8),(120.6,357),(121.6,361.3),(122.5,366.8),(124.3,374),(126.1,381.1)]),.85),
        "超泉北翼折接":(LineString([(110.4,352.9),(114.4,355.3),(118.7,354.8),(120.6,357)]),.65),
        "岭南堂北阶至庭边":(LineString([(132.9,421.8),(133.9,427.9),(134.1,432.6),(134.4,435.4)]),.9),
        "北湖南缘横路":(roads["way/301319409/1"],1.12),
        "岭南堂北草芯测试线":(LineString([(134.1,432.6),(132.8,448),(136.3,467),(137.3,478)]),.85),
    }
    results={}
    for name,(line,offset) in references.items():
        xyz=station_set(line,side=offset)
        raw=test_group(mesh_data,xyz)
        results[name]={"approximate_control_line":list(line.coords),"length_m":round(line.length,3),"side_probe_spacing_m":offset,
                       "center":count_rows(raw[::3]),"all":count_rows(raw),"point_records":raw}
    return results


def survey_tree_anchors(mesh_data):
    anchors=[a for a in read(WORK/"旧树和标记.json") if 120<=a[1]<=149 and 432<=a[2]<=478]
    positions=np.asarray([a[1:3] for a in anchors])
    return [{"id":a[0],"stored_z_m":a[3], "height_m":a[4],"foot_minus_ground_m":round(a[3]-p["z_m"],3),**p}
            for a,p in zip(anchors,test_group(mesh_data,positions),strict=True)]


def inventory():
    frozen=read(FROZEN)
    areas={"北草地":box(120,432,149,478),"蓝白顶待核区":box(44,476,55,487),
           "伍沾德堂西侧":box(53,439,73,489)}
    result={}
    for name,area in areas.items():
        result[name]={}
        for key in ("roads","mass_outlines","water","open_areas"):
            rows=[]
            for row in frozen[key]:
                g=shape(row.get("geometry_local") or row.get("shape"))
                shared=g.intersection(area)
                if shared.length>.01:
                    rows.append({"id":row.get("osm_id") or row.get("part_id"),"name":row.get("name"),
                                 "length_m":round(shared.length,3),"area_m2":round(shared.area,3)})
            result[name][key]=rows
    return result


if __name__=="__main__":
    mesh_data=read_mesh()
    paths=probe_lines(mesh_data)
    tree_anchors=survey_tree_anchors(mesh_data)
    data={"source_white_sha256":mesh_data[-1],"source_surface_archive_sha256":sha(WORK/"同坐标支承.npz"),
          "point_probes":paths,"old_visible_tree_anchors":tree_anchors,"frozen_local_features":inventory(),
          "quality_note":"地表支承、原面类别与实际近照分别记录。草芯测试线用于识别地面，非道路建议。"}
    (HERE/"白模地表路线读数.json").write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
    for key,p in paths.items():
        print(key, p["center"],flush=True)
    for r in tree_anchors:
        print(r["id"],r["foot_minus_ground_m"],flush=True)
