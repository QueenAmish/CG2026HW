"""Reconcile saved terrain, reinstated granite and surveyed side paths in V01 coordinates."""
import math
from pathlib import Path
from collections import Counter

import numpy as np
import shapely as sh
from shapely.geometry import Polygon, LineString, Point, box, shape, mapping
from shapely.ops import transform

from project_r16 import ROOT, REVIEW, WORK, ROADS, BUILD, R09, SCOPE, read, write, digest
from survey_r16 import Mesh

CAPTURE="衔接支承"
STAGE=WORK/"衔接地形白模.blend"
DESIGN=ROADS/"完整场地与通廊.npz"
KEEP=ROADS/"路网与树根避让.geojson"
REGION=Polygon(SCOPE)
U=np.array([.98058,-.19612])
V=np.array([-U[1],U[0]])


def close_seams(g,eps=.0004):
    return g.buffer(eps,quad_segs=1,join_style="mitre").buffer(-eps,quad_segs=1,join_style="mitre").simplify(.00015)


def footprint(tri):
    f=sh.polygons(tri[:,:,:2])
    return close_seams(sh.union_all(f[sh.area(f)>1.e-8],grid_size=.00001))


def triangles(g):
    pieces=sh.get_parts(g)
    pieces=pieces[(sh.get_type_id(pieces)==3)&(sh.area(pieces)>1.e-8)]
    if not len(pieces):
        return np.empty((0,3,2))
    tr=sh.get_parts(sh.constrained_delaunay_triangles(pieces))
    tr=tr[(sh.get_type_id(tr)==3)&(sh.area(tr)>1.e-8)]
    return sh.get_coordinates(tr).reshape(-1,4,2)[:,:3]


def read_layers():
    raw=read(WORK/(CAPTURE+"索引.json"))
    assert raw["source"]==digest(STAGE)
    with np.load(WORK/(CAPTURE+".npz")) as data:
        parts={k:data[k] for k in data}
    all_bed=[]
    for src in raw["surfaces"]:
        key=src["k"]
        if key.startswith(("R16/ROAD/PAVING/","R152/SHORE/","R16/ENTRY038/","R15/CONTEXT/NORTH-LAKE")):
            continue
        xyz=parts[src["token"]]
        all_bed.append(xyz)
    bed=np.vstack(all_bed)
    return raw,parts,bed


def west_edge(bed):
    # Complete the narrow soil shoulder lost to the old authored crop. Match the
    # saved western edge at each sample and extrapolate a small outward crossfall.
    sub=bed[(bed[:,:,0].min(1)<-30)&(bed[:,:,1].min(1)<442)&(bed[:,:,1].max(1)>386)]
    outer=REGION.intersection(box(-51,390.8,-33,438.8))
    missing=outer.difference(footprint(sub))
    area=sh.union_all([p for p in sh.get_parts(missing) if p.area>1]).buffer(.00065,join_style="mitre")
    p=sh.polygons(sub[:,:,:2])
    # Re-triangulate small strips so interpolation across bends never spans the full length.
    strips=[area.intersection(box(-54,a,-31,a+.45)) for a in np.arange(390.8,438.8,.45)]
    xy=np.vstack([triangles(g) for g in strips if g.area>1.e-6])
    a=xy.reshape(-1,2)
    j=sh.STRtree(p).nearest(sh.points(a))
    near=sh.get_coordinates(sh.get_point(sh.shortest_line(sh.points(a),p[j]),-1))
    gaps=sh.distance(sh.points(a),p[j]);tr=sub[j]
    n=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0])
    z=tr[:,0,2]-((near-tr[:,0,:2])*n[:,:2]).sum(1)/np.where(abs(n[:,2])<1.e-9,1.,n[:,2])-gaps*.018
    return np.dstack((xy,z.reshape(-1,3))),area


def routes():
    garden=read(ROOT/"园林/R16园林实景参考分区.geojson")["features"]
    by={f["properties"]["component_id"].split("/")[-1]:f for f in garden}
    parts=[]
    def attach(k,points,width,kind,reference):
        line=LineString(points)
        parts.append({"key":k,"xy":np.asarray(line.coords).tolist(),"width":width,"kind":kind,
                      "evidence":reference,"length":line.length})
    for k,r in by.items():
        p=r["properties"]
        if p["action"]!="protect_corridor":continue
        line=shape(r["geometry"])
        if line.geom_type!="LineString":continue
        cid=p.get("osm_id")
        if cid:
            row=next((a for a in read(ROADS/"道路原地表与冻结路网断面.json")["inventory"] if a["id"]==cid),None)
            if row:line=LineString([v[1:3] for v in row["stations"]]).simplify(.012)
        if k=="SLOPE-LOWER":
            line=shape(r["geometry"])
        if k=="LN-S-AXIAL":
            line=LineString([(113.6332,345.4),(113.63,350.15),(116.8,352.65),(120.45,355.6),
                             (122.62,367.41),(124.6,376.7),(125.59,378.30)])
        if k=="JT-W-JOIN":line=LineString([(61.9,470.74),(66.1,469.8),(70.14,468.89)])
        if k=="FS-W-PATH": line=LineString([(-35.96895,394.51298),(-41.46077,417.26059)])
        typ="granite" if k in ("AXIS-W","AXIS-E","LAKE-W","ST-E-JOIN") else "brick"
        if k in ("HOTEL-S-TURN","HOTEL-S-SERVICE","LAKE-S","LN-N-X"):typ="service"
        if k=="SLOPE-DIAGONAL":typ="park"
        if k=="HOTEL-S-STAIRS":typ="stone"
        attach(k,line.coords,p["clear_width_m"],typ,p.get("evidence",[]))
    attach("WZ-E",[(115.72536,460.36379),(112.67787,461.04982),(109.8389,461.6889),(107.,462.328),
                  (102.60,463.318),(100.86,463.71)],3.5,"granite",["586 actual threshold","CAD21"])
    attach("FS-PORCH",[(52.52,426.24),(51.856,425.806),(41.12,427.56)],3.9,"stone",["FS16","CAD21"])
    attach("LN-NORTH",[(133.84,422.96),(134.58,426.8),(135.63,432.4)],4.4,"brick",["LN24N","AIR"])
    attach("FS-B-DOOR",[(-1.,396.65),(-1.5,391.45),(-2.,387.32)],1.58,"brick",["583-B stairs","AIR"])
    attach("FS-C-DOOR",[(-31.14,467.07),(-35.37,467.66),(-39.62,455.13),(-41.16,430.3),(-41.46,417.26)],1.48,"park",["583-C stairs","inferred exterior link"])
    attach("FS-B-ROUND",[(38.48,392.57),(44.9,391.25)],1.48,"brick",["583 B round original apron"])
    attach("FS-C-ROUND",[(54.18,463.08),(60.65,461.78)],1.48,"brick",["583 C round original apron"])
    attach("EAST-BOUNDARY",[(140.7,329.1),(144.3,328.6)],3.5,"service",["OSM way/301016548 partial branch"])
    attach("LOWER-JUNCTION",[(91.51,327.97),(88.,328.72)],1.95,"brick",["OSM way/301016514 partial branch"])
    return parts,by


def make_patches(bed,fixed,west):
    rows,by=routes()
    no_build=[]
    for feature in read(BUILD/"室外接地保留域.geojson")["features"]:
        if feature["properties"]["source_component"]!="site/world_display_surface/paving":
            no_build.append(shape(feature["geometry"]))
    for feature in read(BUILD/"室内地表保护域.geojson")["features"]:
        no_build.append(shape(feature["geometry"]).buffer(.05))
    no_build.append(shape(read(BUILD/"岭南堂入口/接地修正范围.geojson")["features"][0]["geometry"]))
    no_build.append(shape(read(BUILD/"超泉/接地与通行留白.geojson")["features"][0]["geometry"]).buffer(.22))
    for f in read(R09/"冻结空间索引.json")["water"]:
        if f["osm_id"]=="way/291549766":no_build.append(shape(f["geometry_local"]).buffer(.34))
    blocked=sh.union_all(no_build,grid_size=.0001)
    mask=REGION.difference(blocked)
    corridors={}
    for row in rows:
        line=LineString(row["xy"]);w=row["width"]
        corridors[row["key"]]=line.buffer(w*.5,cap_style="flat",join_style="round",quad_segs=12)
    pockets={}
    for k in ("FS-E-PLAZA","ST-E-PLAZA","JT-E-PLAZA","LN-N-COURT","LN-S-COURT"):
        area=shape(by[k]["geometry"]).intersection(mask)
        pockets[k]=area
    # Match the apron to the retained stair at both ends, rather than following
    # aerial parallax into a building.
    pockets["FS-E-PLAZA"]=pockets["FS-E-PLAZA"].union(Polygon([(34.35,410.2),(45.3,407.7),
                    (53.10,444.7),(42.27,447.15)])).intersection(mask)
    pockets["ST-E-PLAZA"]=pockets["ST-E-PLAZA"].union(Polygon([(81.1,359.),(87.7,357.5),
                    (93.1,379.65),(86.8,381.3)])).intersection(mask)
    fu=np.array([113.6332,334.6637])
    island=shape(read(BUILD/"超泉/接地与通行留白.geojson")["features"][0]["geometry"])
    ring=island.buffer(2.78,join_style="mitre").difference(island.buffer(1.44,join_style="mitre"))
    pockets["CHAO-RING"]=ring
    corridors["CHAO-SOUTH"]=LineString([(113.63,319.5),(113.63,325.55)]).buffer(.90,cap_style="flat")
    corridors["CHAO-NORTH"]=LineString([(113.63,343.4),(113.63,348)]).buffer(.90,cap_style="flat")
    # Separate physical pavers, planted islands and fine dark joints.
    allroads=sh.union_all(list(corridors.values())+list(pockets.values()),grid_size=.0002).intersection(mask).buffer(0)
    base=allroads.difference(fixed.buffer(.0025,join_style="mitre"))
    belt=allroads.difference(allroads.buffer(-.108,join_style="round"))
    service=sh.union_all([corridors[r["key"]] for r in rows if r["kind"]=="service"])
    main=sh.union_all([corridors[r["key"]] for r in rows if r["kind"]=="granite"])
    brick=sh.union_all([corridors[r["key"]] for r in rows if r["kind"]=="brick"]+[pockets["LN-N-COURT"],pockets["LN-S-COURT"]])
    variants=[("edge",belt.difference(service)),("granite",main),("service",service),("brick",brick),("stone",allroads)]
    domains=[]
    free=base.buffer(0)
    for k,g in variants:
        g=g.buffer(0)
        owned=sh.intersection(free,g,grid_size=.00015).buffer(0)
        if owned.area>.01:domains.append((k,owned))
        free=sh.difference(free,g,grid_size=.00015).buffer(0)
    return rows,allroads,domains,pockets,blocked


def grid_tiles(geom,kind):
    # The longitudinal direction and stone cut are local to this campus avenue.
    from shapely.affinity import rotate
    angle=-10.38
    u=rotate(geom,-angle,origin=(0,0))
    w,h={"brick":(.38,.24),"granite":(.78,.48),"stone":(.63,.48),"edge":(.52,.52),"service":(2.65,2.65)}[kind]
    x0,y0,x1,y1=u.bounds
    j,i=np.mgrid[math.floor(y0/h)-1:math.ceil(y1/h)+1,math.floor(x0/w)-1:math.ceil(x1/w)+1]
    X=(i.ravel()+(.5*(j.ravel()%2) if kind in ("brick","stone") else 0))*w
    Y=j.ravel()*h
    gap=0. if kind=="service" else .0026 if kind!="edge" else .0018
    boxes=sh.box(X+gap,Y+gap,X+w-gap,Y+h-gap)
    sh.prepare(u)
    valid=sh.intersects(u,boxes)
    blocks=sh.intersection(boxes[valid],u,grid_size=.00005)
    cut=sh.get_parts(blocks)
    cut=cut[(sh.get_type_id(cut)==3)&(sh.area(cut)>.00001)]
    a=math.radians(angle)
    mat=np.array([[math.cos(a),math.sin(a)],[-math.sin(a),math.cos(a)]])
    return sh.transform(cut,lambda xy:xy@mat)


def over_surface(tiles,surface,search):
    # Clip each module to the underlying TIN before interpolating its vertices.
    ti,fi=search.query(tiles,predicate="intersects")
    mesh_parts,parents=sh.get_parts(sh.intersection(tiles[ti],surface.polygons[fi]),return_index=True)
    mask=(sh.get_type_id(mesh_parts)==3)&(sh.area(mesh_parts)>2.5e-7)
    mesh_parts=mesh_parts[mask]
    f=fi[parents[mask]];tiles_id=ti[parents[mask]]
    tri,index=sh.get_parts(sh.constrained_delaunay_triangles(mesh_parts),return_index=True)
    good=(sh.get_type_id(tri)==3)&(sh.area(tri)>3.e-7)
    v=sh.get_coordinates(tri[good]).reshape(-1,4,2)[:,:3]
    index=index[good]
    faces=f[index];ids=tiles_id[index]
    ox=surface.anchor[faces]
    basis=surface.off[faces]
    normal=np.cross(basis[:,0],basis[:,1])
    z=ox[:,None,2]-np.sum((v-ox[:,None,:2])*normal[:,None,:2],axis=-1)/normal[:,None,2]
    ccw=(v[:,1,0]-v[:,0,0])*(v[:,2,1]-v[:,0,1])-(v[:,2,0]-v[:,0,0])*(v[:,1,1]-v[:,0,1])
    result=np.dstack((v,z));result[ccw<0]=result[ccw<0][:,[0,2,1]]
    return result,ids


def run():
    index,data,bed=read_layers()
    extra,west=west_edge(bed)
    fixed=[]
    for r in index["surfaces"]:
        if "R16/ROAD/PAVING/" not in r["k"]:continue
        a=data[r["token"]]
        fixed.append(footprint(a if r["k"].endswith("EAST-SOUTH") else a[a[:,:,1].max(1)<453.]))
    solids=sh.union_all(fixed)
    rows,roads,domains,pockets,blocked=make_patches(bed,solids,west)
    surface=Mesh(np.vstack([bed,extra]))
    arrays={"west_fill":extra}
    support={"base":[], "areas":[]}
    details=[]
    for kind,g in domains:
        tiles=grid_tiles(g,kind)
        pts,ids=over_surface(tiles,surface,surface.tree)
        arrays[kind+"_xyz"]=pts.astype(np.float32)
        arrays[kind+"_ids"]=ids.astype(np.int32)
        role={"type":"Feature","properties":{"kind":kind,"objects":len(np.unique(ids))},"geometry":mapping(g.simplify(.003))}
        details.append(role)
        support["areas"].append({"kind":kind,"plan_area_m2":g.area,"tile_pieces":len(np.unique(ids)),"support_triangles":len(pts)})
        print(kind,"tiles",len(np.unique(ids)),"conforming triangles",len(pts),flush=True)
    np.savez_compressed(DESIGN,**arrays)
    clean=close_seams(roads.union(solids).union(blocked),.002).simplify(.002)
    write(KEEP,{"type":"FeatureCollection","features":[
        {"type":"Feature","geometry":mapping(roads.simplify(.002)),"properties":{"kind":"active_walk_and_court"}},
        {"type":"Feature","geometry":mapping(clean),"properties":{"kind":"vegetation_exclusion"}},
        {"type":"Feature","geometry":mapping(west),"properties":{"kind":"west_fill"}},
        *details]})
    write(REVIEW/"补充通廊与广场.json",{"inputs":index["source"],"surface_archive_sha":digest(DESIGN),
         "routes":rows,"design":support["areas"],"west_shoulder_m2":west.area,"independent_walk_and_plaza_area_m2":roads.area})


if __name__=="__main__":
    run()
