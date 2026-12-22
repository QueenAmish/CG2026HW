"""Lay out straight fitting panels around the two existing drain collars."""

import gzip
import json
import sys

import numpy as np
import shapely as sh
from shapely.geometry import MultiPoint, box, mapping, shape

from plan_r12 import HERE, WORK, BASE_STONE
from audit_ground import Mesh


SAVED=WORK/"合成试样两格栅与相邻石板.npz"
SOURCE=WORK/"R11路面与旧构件保存网格.npz"
OUTPUT=HERE/"格栅局部拼板.json"
PITCH=np.array([.65,.405])
PLAZA_ANGLE=np.radians(-4.30)
COURSES=np.array([[np.cos(PLAZA_ANGLE),-np.sin(PLAZA_ANGLE)],[np.sin(PLAZA_ANGLE),np.cos(PLAZA_ANGLE)]])
JOINT=.007


def xy_transform(poly,matrix,origin):
    return sh.transform(poly,lambda p:(p-origin)@matrix)


def xy_world(poly,matrix,origin):
    return sh.transform(poly,lambda p:p@matrix.T+origin)


def wraps(values,pitch):
    return float(np.angle(np.mean(np.exp(2j*np.pi*values/pitch)))*pitch/(2.*np.pi))


def planned_rectangles(plaza,origin,extent):
    """Recover the saved stagger and both phases from intact surrounding rectangles."""
    neighbors=[]
    for rec in plaza["cells"]:
        p=np.asarray(rec["xy"])
        if len(p)!=4 or rec["edge"] or np.linalg.norm(p.mean(0)-origin)>3.2:
            continue
        v=(p-origin)@COURSES
        if np.max(abs(np.ptp(v,axis=0)-PITCH+JOINT))<.00010:
            neighbors.append(v.min(axis=0)-JOINT/2.)
    xyz=np.array(neighbors)
    if len(xyz)<10:
        raise ValueError("原广场错缝起排依据不足。")
    b_phase=wraps(xyz[:,1],PITCH[1])
    lane=np.round((xyz[:,1]-b_phase)/PITCH[1]).astype(int)
    phase=[wraps(xyz[lane%2==i,0],PITCH[0]) for i in range(2)]
    chosen=[]
    for j in range(-5,6):
        b=b_phase+j*PITCH[1]
        for i in range(-5,6):
            a=phase[j%2]+i*PITCH[0]
            size=box(a,b,a+PITCH[0],b+PITCH[1])
            panel=box(a+JOINT/2.,b+JOINT/2.,a+PITCH[0]-JOINT/2.,b+PITCH[1]-JOINT/2.)
            if xy_world(size,COURSES,origin).intersects(extent):
                chosen.append((xy_world(size,COURSES,origin),xy_world(panel,COURSES,origin)))
    return chosen


def frame_axes(collar,origin):
    shape=MultiPoint(collar[:,:2]).minimum_rotated_rectangle
    p=np.array(shape.exterior.coords[:-1])
    d=np.roll(p,-1,axis=0)-p
    d/=np.linalg.norm(d,axis=1)[:,None]
    horizontal=d[np.argmax(d[:,0])]
    matrix=np.column_stack((horizontal,[-horizontal[1],horizontal[0]]))
    return shape,matrix,xy_transform(shape,matrix,origin).bounds


def collar_panels(panel,matrix,origin,opening,outer_first):
    # Four straight strips surround the existing rectangle. The strip boundaries
    # meet on a narrow real joint rather than producing diagonal offcut chains.
    a,b,c,d=opening
    clear=.0063
    inset=JOINT*.5
    west,south,east,north=a-clear,b-clear,c+clear,d+clear
    if outer_first=="horizontal":
        strips=(box(-5,-5,5,south),box(-5,north,5,5),
                box(-5,south+inset,west,north-inset),box(east,south+inset,5,north-inset))
    else:
        strips=(box(-5,-5,west,5),box(east,-5,5,5),
                box(west+inset,-5,east-inset,south),box(west+inset,north,east-inset,5))
    gp=xy_transform(panel,matrix,origin)
    remainder=gp.intersection(box(west,south,east,north))
    if remainder.area<1.e-6:
        return [panel]
    panels=[]
    for rect in strips:
        cut=gp.intersection(rect)
        if cut.area>.0038:
            panels.append(xy_world(cut,matrix,origin))
    return panels


def slabs_near(xyz,ids,center):
    valid=np.any((xyz[:,:2]-center)**2>2.9**2,axis=1)
    nearby=np.unique(ids[~valid])
    chosen=np.isin(ids,nearby)
    coords=xyz[chosen]
    codes=ids[chosen]
    items=[]
    for number in nearby:
        points=coords[codes==number]
        footprint=MultiPoint(points[:,:2]).convex_hull
        items.append((int(number),footprint))
    return items


def gaps(domain,occupied,collar):
    area=domain.difference(occupied.union(collar)).area
    minx,miny,maxx,maxy=domain.bounds
    x=np.arange(minx,maxx,.004)
    y=np.arange(miny,maxy,.004)
    xx,yy=np.meshgrid(x,y,indexing="xy")
    samples=sh.points(xx.ravel(),yy.ravel())
    usable=samples[sh.covers(domain,samples)]
    dist=sh.distance(usable,occupied.union(collar))
    return {"open_area_m2":float(area),"max_unsupported_radius_m":float(dist.max(initial=0.)),
            "max_open_width_proxy_m":2.*float(dist.max(initial=0.)),"sample_pitch_m":.004}


def prepare(plaza,d,n):
    collar=d[f"collar{n}_xyz"]
    iron=d[f"iron{n}_metal"]
    center=iron[:,:2].mean(axis=0)
    shape,matrix,opening=frame_axes(collar,center)
    snag=shape.buffer(.125,join_style="mitre")
    chosen=planned_rectangles(plaza,center,snag)
    scope=sh.union_all([g for g,_ in chosen])
    before=slabs_near(d["apron_xyz"],d["apron_ids"],center)
    retired=[(i,p) for i,p in before if p.intersection(scope).area>p.area*.85]
    protected=sh.union_all([p for i,p in before if i not in {k for k,_ in retired}])
    old=sh.union_all([p for i,p in retired])
    panels=[]
    for _,plate in chosen:
        panels.extend(collar_panels(plate,matrix,center,opening,"horizontal" if n==1 else "vertical"))
    fill=sh.union_all(panels)
    if fill.intersection(protected).area>.00005 or fill.intersection(shape).area>1.e-8:
        raise ValueError(f"新接板与原保留石件或格栅接石相交 D0{n}")
    if len(retired)<3 or scope.area>3.0:
        raise ValueError(f"超过格栅局部修正范围 D0{n}")
    report={"id":f"D0{n}","center_xy_m":center.tolist(),"scope":mapping(scope),"scope_area_m2":scope.area,
            "old_units":[i for i,p in retired],"old_projected_gaps":gaps(scope,old,shape),
            "new_planned_projected_gaps":gaps(scope,fill,shape),"proposed_panels":len(panels)}
    report["panels"]=[np.asarray(sh.orient_polygons(p).exterior.coords[:-1]).round(6).tolist() for p in panels]
    return report


def profiles():
    definitions=(
        ("71立面左坡横断面",[383.62,378.0],[383.62,387.5]),
        ("71立面中部横断面",[394.0,378.0],[394.0,387.5]),
        ("活动照对读沿广场",[407.0,383.2],[376.0,383.2]),
        ("格栅1局部近南北坡",[383.62,378.94],[383.62,379.34]),
    )
    with np.load(SOURCE) as data:
        target=Mesh(data["ground_triangles"])
        done=[]
        for title,first,last in definitions:
            xy=np.linspace(first,last,1+int(np.ceil(np.linalg.norm(np.subtract(first,last))/.25)))
            z,_=target.sample(xy)
            ds=np.linalg.norm(xy[1]-xy[0])
            slope=np.diff(z)/ds
            done.append({"meaning":title,"step_m":ds,"profile_xyz_m":np.column_stack((xy,z)).tolist(),
                         "from_z_m":float(z[0]),"to_z_m":float(z[-1]),"length_m":ds*(len(z)-1),
                         "net_slope_pct":100.*float((z[-1]-z[0])/(ds*(len(z)-1))),
                         "maximum_local_absolute_slope_pct":100.*float(np.max(abs(slope)))})
    return done


def measure_saved():
    report_path=HERE/"格栅直缝保存回读.json"
    r=json.loads(report_path.read_text(encoding="utf-8"))
    source=json.loads(OUTPUT.read_text(encoding="utf-8"))
    values=[]
    stages=[("before","格栅直缝初始保存网格.npz"),("after","格栅直缝改后保存网格.npz")]
    for row in source["drains"]:
        key=row["id"]
        center=np.asarray(row["center_xy_m"])
        n=key[-1]
        area=shape(row["scope"])
        results={}
        for k,name in stages:
            with np.load(WORK/name) as d:
                collar=MultiPoint(d[f"collar{n}_xyz"][:,:2]).minimum_rotated_rectangle
                pavement=[p for i,p in slabs_near(d["apron_xyz"],d["apron_ids"],center) if p.intersects(area)]
                if f"{key}_new_xyz" in d:
                    pavement.extend(p for i,p in slabs_near(d[f"{key}_new_xyz"],d[f"{key}_new_ids"],center))
                results[k]=gaps(area,sh.union_all(pavement),collar)
        if results["after"]["max_open_width_proxy_m"]>.018:
            raise ValueError(f"保存后仍留有不自然的宽缝 {key} {results}")
        values.append({"id":key,**results})
    r["saved_solid_projected_openings"]=values
    report_path.write_text(json.dumps(r,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("R12 SAVED JOINT WIDTHS",values)


def main():
    if "--readback" in sys.argv:
        measure_saved()
        return
    with gzip.open(BASE_STONE,"rt",encoding="utf-8") as f:
        baseline=json.load(f)
    plaza=next(x for x in baseline["areas"] if x["id"]=="N01")
    with np.load(SAVED) as d:
        drains=[prepare(plaza,d,n) for n in (1,2)]
    result={"revision":"R12-ROAD-GRATE-JOINT-01","source_R11_sha256":baseline["input_scene_sha256"],
            "source_N01_closed_units":11130,"drains":drains,"source_grade_profiles":profiles()}
    OUTPUT.write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+"\n",encoding="utf-8")
    print("R12 GRATE PLAN",[(r["id"],len(r["old_units"]),r["proposed_panels"],r["scope_area_m2"],r["old_projected_gaps"],r["new_planned_projected_gaps"]) for r in drains])
    print("R12 GRADES",[(r["meaning"],r["from_z_m"],r["to_z_m"],r["net_slope_pct"],r["maximum_local_absolute_slope_pct"]) for r in result["source_grade_profiles"]])


if __name__=="__main__":
    main()
