"""Cut the saved public ground against the exact R17 projected interface."""

from collections import Counter
from itertools import pairwise

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape

from north_common import (CAMPUS_Y_MIN, CITY, CLIPPED, CLIP_NOTE, DECK, PAVING, RAW_MESH, RAW_NOTE, R15, SELECTION,
                          fingerprint, put, read)


GRID=.00001
MIN_PROJECTED_AREA=1.e-8
ROAD_KEY=CITY+"GROUND/carriageway"
OPEN_ROOF=CITY+"STRUCT/BOX/ROOF"
GROUND_KEY=CITY+"GROUND/city_ground"


def surfaces(points):
    return sh.polygons(np.asarray(points)[:,:,:2])


def pieces(geometry):
    if geometry is None or geometry.is_empty:
        return
    if geometry.geom_type=="Polygon":
        if geometry.area>MIN_PROJECTED_AREA:
            yield geometry
    else:
        for sub in getattr(geometry,"geoms",()):
            yield from pieces(sub)


def area_union(points):
    polys=surfaces(points)
    polys=polys[sh.area(polys)>MIN_PROJECTED_AREA]
    return sh.union_all(polys,grid_size=GRID).buffer(0)


def full_mesh(raw,key):
    return {attr:raw[key+"_"+attr] for attr in ("world","tri","parent","mat","source","uv")}


def units_outside(source,cut):
    vertices=source["world"]
    tris=source["tri"]
    e=np.concatenate([tris[:,[0,1]],tris[:,[1,2]],tris[:,[2,0]]])
    graph=coo_matrix((np.ones(len(e),np.int8),(e[:,0],e[:,1])),shape=(len(vertices),len(vertices)))
    count,labels=connected_components(graph,directed=False,return_labels=True)
    bounds_min=np.full((count,2),np.inf)
    bounds_max=np.full((count,2),-np.inf)
    np.minimum.at(bounds_min,labels,vertices[:,:2])
    np.maximum.at(bounds_max,labels,vertices[:,:2])
    bbox=sh.box(*bounds_min.T,*bounds_max.T)
    outside=~sh.intersects(cut.buffer(.0003),bbox)
    use=outside[labels[tris[:,0]]]
    gathered=tris[use]
    select,remap=np.unique(gathered,return_inverse=True)
    return {"v":vertices[select],"f":remap.reshape(-1,3),"material":source["mat"][use],
            "source":source["source"][use],"uv":source["uv"][:,use,:,:].reshape((len(source["uv"]),int(use.sum())*3,2)),
            "face_lengths":np.full(int(use.sum()),3,"i4")}, {"trimmed_unit_count":int((~outside).sum()),
                                                                "retained_unit_count":int(outside.sum())}


def tabs_on_surface(source,row,cut):
    all_tri=source["world"][source["tri"]]
    direction=np.cross(all_tri[:,1]-all_tri[:,0],all_tri[:,2]-all_tri[:,0])[:,2]
    take=np.flatnonzero(direction>1.e-10)
    if row["cut"]=="deck":
        roof_faces=int(row["properties"].get("roof_polygons_first",25067))
        take=take[source["parent"][take]<roof_faces]
    old=all_tri[take]
    outlines=surfaces(old)
    problems=sh.intersects(cut,outlines)
    kept=~problems
    points=[*old[kept]]
    mat=source["mat"][take][kept].tolist()
    surface_code=source["source"][take][kept].tolist()
    uv=[o.tolist() for o in source["uv"][:,take[kept]].transpose(1,0,2,3)]
    for index in np.flatnonzero(problems):
        if cut.covers(outlines[index]):
            continue
        else_domain=sh.difference(outlines[index],cut,grid_size=GRID)
        tri=old[index]
        u=tri[1]-tri[0]
        v=tri[2]-tri[0]
        det=u[0]*v[1]-u[1]*v[0]
        if abs(det)<1.e-12:
            continue
        for shape in pieces(else_domain):
            for tri_poly in sh.constrained_delaunay_triangles(shape).geoms:
                if tri_poly.area<=MIN_PROJECTED_AREA:
                    continue
                simple=sh.orient_polygons(tri_poly)
                xy=np.asarray(simple.exterior.coords[:-1])
                k=xy-tri[0,:2]
                along=(k[:,0]*v[1]-k[:,1]*v[0])/det
                side=(u[0]*k[:,1]-u[1]*k[:,0])/det
                weights=np.column_stack([1-along-side,along,side]); z=weights@tri[:,2]
                points.append(np.column_stack([xy,z]))
                mat.append(int(source["mat"][take[index]]))
                surface_code.append(int(source["source"][take[index]]))
                uv.append((weights @ source["uv"][:,take[index],:,:]).tolist())
    pts=np.asarray(points,dtype=float)
    vertices,new_idx=np.unique(np.round(pts.reshape(-1,3),5),axis=0,return_inverse=True)
    f0=new_idx.reshape(-1,3)
    keep=(f0[:,0]!=f0[:,1])&(f0[:,1]!=f0[:,2])&(f0[:,2]!=f0[:,0])
    _,first=np.unique(np.sort(f0,axis=1),return_index=True,axis=0)
    use=np.sort(first[keep[first]])
    top=f0[use]
    mat=np.asarray(mat,dtype="i4")[use]
    surface_code=np.asarray(surface_code,dtype="i4")[use]
    uv=np.asarray(uv).transpose(1,0,2,3)[..., :2] if len(source["uv"]) else np.empty((0,len(f0),3,2))
    uv=uv[:,use]
    depth={"deck":.35,"road_solid":.19}.get(row["cut"],0.)
    trace={"contract":"stable local Z and R17 outside only","depth_m":depth,
           "source_top_faces":len(old),"source_faces_touched":int(problems.sum()),"retained_top_faces":len(top),
           "plan_area_m2":float(area_union(vertices[top]).area)}
    if depth:
        return close_top(vertices,top,mat,surface_code,uv,depth),trace
    return {"v":vertices,"f":top,"material":mat,"source":surface_code,
            "uv":uv.reshape((len(uv),len(top)*3,2)),"face_lengths":np.full(len(top),3,"i4")},trace


def close_top(v,tri,mat,codes,uv,depth):
    n=len(v)
    v=np.concatenate([v,v-[0.,0.,depth]])
    edges=np.concatenate([tri[:,[0,1]],tri[:,[1,2]],tri[:,[2,0]]])
    _,first,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True,return_index=True)
    choice=first[count==1]
    q=edges[choice]
    side=np.column_stack([q[:,1],q[:,0],q[:,0]+n,q[:,1]+n])
    f=np.concatenate([tri.ravel(),(tri[:,[2,1,0]]+n).ravel(),side.ravel()])
    source=choice%len(tri)
    uv_side=[]
    for l in uv:
        a,b=[],[]
        for edge_index in choice:
            side_index,face=divmod(int(edge_index),len(tri))
            indices=((0,1), (1,2), (2,0))[side_index]
            a.append(l[face,indices[0]])
            b.append(l[face,indices[1]])
        a=np.asarray(a);b=np.asarray(b)
        uv_side.append(np.stack([b,a,a,b],axis=1).reshape(-1,2))
    base=np.concatenate([uv.reshape(len(uv),len(tri)*3,2),uv[:,:, [2,1,0]].reshape(len(uv),len(tri)*3,2)],axis=1)
    full=np.concatenate([base,np.stack(uv_side)],axis=1) if uv_side else np.empty((0,len(f),2))
    return {"v":v,"f":f,"material":np.concatenate([mat,mat,mat[source]]),
            "source":np.concatenate([codes,codes,codes[source]]),"uv":full,
            "face_lengths":np.concatenate([np.full(len(tri)*2,3,"i4"),np.full(len(side),4,"i4")])}


def transition_controls(plan):
    line=shape(plan["transition_way"])
    start=np.asarray(line.coords[0]); end=np.asarray(line.coords[-1]); direction=(end-start)/line.length
    n=np.array([-direction[1],direction[0]])
    controls=[]
    for s in np.arange(7.0,line.length+2.85,.14):
        p=start+direction*s
        for u in (-.73,0.,.73):
            controls.append({"station":float(s),"side":u,"xy":(p+u*n).tolist()})
    return controls


def checkpoints():
    data=read(R15/"市政道路"/"市政道路装配.json")
    vehicle=[]
    for direction, row in data["carriage_route"].items():
        coords=np.asarray(row,dtype=float)
        for p in coords[3:-3:13]:
            vehicle.append({"xyz":p[:3].tolist(),"direction":direction})
    walk=[]
    for point in np.asarray(data["slow_stations"],dtype=float)[4:-4:11]:
        walk.append(point[:3].tolist())
    quay=np.asarray(data["bank_stations"],dtype=float)[16:-16:37]
    bank_controls=[p[:3].tolist() for p in quay]
    return vehicle,walk,bank_controls


def run():
    plan,receipt=read(SELECTION),read(RAW_NOTE)
    with np.load(RAW_MESH) as raw, np.load(R15/"市政道路"/"市政分层铺面.npz") as city:
        campus=np.concatenate([raw[key] for key in sorted(raw.files) if key.startswith("t") and key.endswith("_xyz")])
        covered=area_union(campus)
        responsibility_limit=box(-1000.,-1000.,1000.,CAMPUS_Y_MIN)
        home_mask=sh.union_all([covered,responsibility_limit],grid_size=GRID)
        roof=next(r for r in receipt["objects"] if r["id"]==OPEN_ROOF)
        roof_data=full_mesh(raw,roof["token"])
        box_projected=area_union(roof_data["world"][roof_data["tri"]])
        open_motor=area_union(city["carriageway"]).difference(box_projected).buffer(0)
        checkprint=[]
        datasets={r["token"]:r for r in receipt["objects"] if r["cut"]}
        output={}
        for key, rec in datasets.items():
            source=full_mesh(raw,key)
            if rec["id"] in {GROUND_KEY,DECK,PAVING}:
                cut=sh.union_all([home_mask,open_motor.buffer(.0002)],grid_size=GRID)
            else:
                cut=home_mask
            if rec["cut"]=="units":
                generated,outcome=units_outside(source,cut)
            else:
                generated,outcome=tabs_on_surface(source,rec,cut)
            if len(generated["v"])<3:
                outcome["omitted_already_supported"]=True
            checkprint.append({"token":key,"old_id":rec["id"],"old_faces":rec["actual_faces"],"faces":len(generated["face_lengths"]),
                               **outcome})
            output.update({key+"_"+name:value for name,value in generated.items()})
    np.savez_compressed(CLIPPED,**output)
    vehicle,walk,bank=checkpoints()
    put(CLIP_NOTE,{"candidate_sources":receipt["white_and_material_R17_interfaces"],
                   "old_format_cut_report":checkprint,"foot_way":transition_controls(plan),
                   "carriageway":vehicle,"slow_underpass":walk,"quay_source":bank,
                   "old_projected_campus_geometry":mapping(covered),"open_motor_geometry":mapping(open_motor),
                   "authored_covered_box_plan":mapping(box_projected),"responsibility_y_min_m":CAMPUS_Y_MIN,"selected_count":receipt["object_count"],
                   "archive_raw_sha256":receipt["scene_sha256"],"clip_fingerprint":fingerprint(CLIPPED)})
    print("North trimmed assets",[(i["old_id"],i["faces"]) for i in checkprint],flush=True)


if __name__=="__main__":
    run()
