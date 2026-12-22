"""Extract actual legacy paving phases and cut all new beds in world XY."""

from collections import Counter
from dataclasses import dataclass
import gzip
import json
from pathlib import Path

import numpy as np
import shapely as sh
from shapely.geometry import LineString, Point, Polygon, box, mapping, shape
from shapely.ops import substring


HERE=Path(__file__).resolve().parent
R11=HERE.parent
V02=R11.parent
WORK=HERE/"取证暂存"
GRID=1.e-5
COLORS=("松园 · 松园路花岗岩","松园 · 浅色花岗岩","松园 · 深色石缝")
WASH="松园 · 岸边水洗石"
LANE="松园 · 回转道灰石"
WALK="松园 · 园路小料石"
EDGE="松园 · 浅色花岗岩"
OWL=box(163.,274.,485.,434.)


def read(file):
    return json.loads(file.read_text(encoding="utf-8-sig"))


def pieces(value):
    if value.geom_type=="Polygon" and value.area>1.e-8:
        yield value
    else:
        for child in getattr(value,"geoms",()):
            yield from pieces(child)


def polygonal(value):
    return sh.union_all(list(pieces(value)),grid_size=GRID)


def circular(values,step,weights):
    result=np.sum(weights*np.exp(2j*np.pi*values/step))/sum(weights)
    return float(np.angle(result)*step/(2*np.pi)%step),float(abs(result))


def legacy_profile(snap,source):
    tri=snap[source["key"]]
    mat=snap[source["key"]+"_materials"]
    a,b=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]
    det=a[:,0]*b[:,1]-a[:,1]*b[:,0]
    vertical=(abs(det)<2.e-8)&(np.ptp(tri[:,:,2],axis=1)>.001)
    side=tri[vertical,:,:2]
    vector=side-np.roll(side,1,axis=1)
    norms=np.linalg.norm(vector,axis=2)
    far=np.argmax(norms,axis=1)
    i=np.arange(len(side))
    length=norms[i,far]
    v=vector[i,far]
    centers=side[i,far]-v*.5
    broad=length>.05
    angle=np.angle(np.sum(length[broad]*np.exp(4j*np.arctan2(v[broad,1],v[broad,0]))))/4.
    local=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
    point=centers@local
    parallel=abs(v@local[:,1])<.001
    middle=np.median(point[:,1])
    inner=np.abs(point[:,1]-middle)<1.55
    narrow=.5328
    candidate=parallel&broad&inner
    offset,narrow_score=circular(point[candidate,1],narrow,length[candidate])
    strip=((point[:,1]-offset)//narrow).astype(int)
    candidates=broad&~parallel&inner
    longitudinal,phase_scores=[],[]
    for parity in (0,1):
        selected=candidates&(strip%2==parity)
        phase,score=circular(point[selected,0],.72,length[selected])
        longitudinal.append(phase)
        phase_scores.append(score)
    top=abs(det)>.00005
    rows=((tri.mean(1)[:,:2]@local[:,1]-offset)//narrow).astype(int)
    tones={}
    for i in np.unique(rows[top]):
        tones[int(i)]=int(Counter(mat[top&(rows==i)]).most_common(1)[0][0])
    return {"id":source["id"],"direction_deg":float(np.degrees(angle)),"along_pitch_m":.72,
            "across_pitch_m":narrow,"joint_m":.008,"across_phase_m":offset,"along_phase_by_parity_m":longitudinal,
            "phase_concentration":[narrow_score,*phase_scores],"visible_row_slot":tones}


@dataclass(frozen=True)
class Route:
    id: str
    name: str
    line: LineString
    width: float
    codes: tuple
    material: str
    pitch: tuple
    ks: float = .15
    style: str = "stone"
    legacy: dict | None = None


def routes(west,east):
    frozen=read(V02/"M3-核心区步行接合R09/冻结空间索引.json")
    lines={r["osm_id"]:shape(r["geometry_local"]) for r in frozen["roads"]}
    main=lines["way/301016548"]
    branch=lines["way/301016530"]
    chain=main.project(Point(433.4204937,282.9481004))
    old_start=main.project(Point(203.90,319.46))
    old_end=main.project(Point(327.00,299.75))
    lake_east=LineString([(309.2,366.3),(312.5,359.3),(316.,350.2),(318.6,342.7),
                          (320.3,334.8),(322.1,329.4)])
    along=LineString([(297.49,370.21),(302.3,368.5),(309.2,366.3),(316.,366.55),(324.95,366.66)])
    return [
        Route("S01","松园路西续接",substring(main,0,old_start+1.05),3.5,(47,123,211),COLORS[0],(.72,.5328),.14,"granite",west),
        Route("S02","松园路东续接",substring(main,old_end-1,chain),3.5,(123,211),COLORS[0],(.72,.5328),.14,"granite",east),
        Route("S03","松园路东南弯",substring(main,chain,chain+21),3.5,(123,211),COLORS[0],(.72,.5328),.14,"granite"),
        Route("S04","松园路东北分岔",substring(branch,0,45.5),4.25,(201,),LANE,(.60,.444),.13),
        Route("S05","松园路南岔石步道",lines["way/1075559584"],1.8,(1,204,212),WALK,(.48,.34),.105),
        Route("S06","样板西南混凝土人行道",lines["way/301016442"],1.8,(1,100,212),LANE,(1.30,.84),.095,"concrete"),
        Route("P01","沿湖东侧园路",lake_east,1.66,(202,),WASH,(.49,.356),.105),
        Route("P02","湖北林径至同舟轩",substring(along,1.2,along.length),1.64,(202,),WASH,(.48,.346),.105),
        Route("P03","同舟轩西引道接铺",LineString([(324.95,366.66),(332.88,369.62)]),1.65,(202,),WASH,(.48,.346),.095),
    ]


def corridor(line,width):
    return line.buffer(width*.5,cap_style="flat",join_style="round",quad_segs=8)


def support_clip(tri,codes,domain,ok):
    lo,hi=tri[:,:,:2].min(1),tri[:,:,:2].max(1)
    a,b,c,d=domain.bounds
    take=(hi[:,0]>=a)&(lo[:,0]<=c)&(hi[:,1]>=b)&(lo[:,1]<=d)&np.isin(codes,ok)
    faces=sh.polygons(tri[take,:,:2])
    valid=sh.area(faces)>1.e-8
    faces=faces[valid]
    return polygonal(sh.intersection(sh.union_all(faces,grid_size=GRID),domain,grid_size=GRID))


def faces_xy(mesh,buff=0.):
    a,b=mesh[:,1,:2]-mesh[:,0,:2],mesh[:,2,:2]-mesh[:,0,:2]
    valid=abs(a[:,0]*b[:,1]-a[:,1]*b[:,0])>1.e-8
    coverage=polygonal(sh.union_all(sh.polygons(mesh[valid,:,:2]),grid_size=GRID))
    return coverage.buffer(buff) if buff else coverage


def obstacles(source,snaps):
    p=[]
    for r in source["paving_original"]+source["keep_visible_geometry"]:
        p.append(faces_xy(snaps[r["key"]],.004 if r in source["paving_original"] else .028))
    p.extend(Point(t["xyz"][:2]).buffer(.25,quad_segs=10) for t in source["nearby_woody_roots"])
    return polygonal(sh.union_all(p,grid_size=GRID))


def cuts_for_grid(poly):
    if poly.area<.010:
        return []
    shape0=poly.simplify(.0015,preserve_topology=True)
    if shape0.interiors or shape0.area<shape0.convex_hull.area*.968:
        return [t for t in sh.constrained_delaunay_triangles(shape0).geoms if t.area>.008]
    return [shape0]


def clipped_cells(area,angle,pitch,anchor,phases,joint,materials,kerb=False):
    theta=np.radians(angle)
    matrix=np.array([[np.cos(theta),-np.sin(theta)],[np.sin(theta),np.cos(theta)]])
    local=polygonal(sh.transform(area,lambda p:p@matrix))
    if local.is_empty:
        return []
    alo,blo,ahi,bhi=local.bounds
    out=[]
    for j in range(int(np.floor((blo-anchor)/pitch[1])),int(np.ceil((bhi-anchor)/pitch[1]))):
        phase=phases[j%2]
        v=anchor+j*pitch[1]
        for i in range(int(np.floor((alo-phase)/pitch[0])),int(np.ceil((ahi-phase)/pitch[0]))):
            u=phase+i*pitch[0]
            cell=box(u+joint/2,v+joint/2,u+pitch[0]-joint/2,v+pitch[1]-joint/2)
            g=sh.intersection(cell,local,grid_size=GRID)
            for poly in pieces(g):
                for cut in cuts_for_grid(poly):
                    if cut.minimum_clearance<.001:
                        continue
                    ring=np.asarray(sh.orient_polygons(cut).exterior.coords[:-1])@matrix.T
                    out.append({"xy":ring.round(6).tolist(),"material":materials[j%len(materials)],"edge":kerb})
    return out


def frame_plans(route,source):
    if route.legacy:
        p=route.legacy
        return [(source,p["direction_deg"],p["across_phase_m"],p["along_phase_by_parity_m"])]
    coords=np.array(route.line.coords)
    station=0.
    allocated=Polygon()
    out=[]
    for i,(a,b) in enumerate(zip(coords,coords[1:])):
        length=np.linalg.norm(b-a)
        if length<.08:
            continue
        t=(b-a)/length
        station+=length
        # Shared curve corners are taken only once, with the nearest segment's orientation.
        end=route.line.length if i==len(coords)-2 else min(route.line.length,station+.49)
        begin=max(0.,station-length-.40)
        line=substring(route.line,begin,end)
        shape0=polygonal(sh.intersection(source,corridor(line,route.width+.04),grid_size=GRID).difference(allocated))
        if shape0.is_empty:
            continue
        allocated=sh.union(allocated,shape0,grid_size=GRID)
        angle=float(np.degrees(np.arctan2(t[1],t[0])))
        lateral=a@np.array([-t[1],t[0]])-route.width/2
        linear=float(a@t)
        phases=(linear,linear+(.50 if route.style!="concrete" else 0.)*route.pitch[0])
        out.append((shape0,angle,float(lateral),phases))
    return out


def prepare(routes,data,keep):
    ground,codes=data["ground_triangles"],data["ground_codes"]
    claimed=Polygon()
    fork_pts=[(256.29435,311.49321),(285.42646,306.58910),(288.82769,306.02217),
              (351.41969,296.03847),(414.58733,285.95329),(309.2,366.3),(324.95,366.66),(322.1,329.4)]
    void=polygonal(sh.union_all([Point(p).buffer(2.15 if n<5 else .94,quad_segs=11) for n,p in enumerate(fork_pts)]))
    sections=[]
    for route in routes:
        candidate=corridor(route.line,route.width).intersection(OWL)
        original=support_clip(ground,codes,candidate,route.codes)
        reserved=polygonal(original.difference(keep).difference(claimed))
        if reserved.area<.15:
            continue
        claimed=sh.union(claimed,reserved,grid_size=GRID)
        shell=polygonal(reserved.difference(corridor(route.line,route.width-2*route.ks)).difference(void))
        road=[]
        for scope,angle,start,phase in frame_plans(route,reserved):
            border=polygonal(scope.intersection(shell))
            field=polygonal(scope.difference(border))
            colors=COLORS if route.style=="granite" else (route.material,)
            joint=.008 if route.style=="granite" else .007 if route.style!="concrete" else .006
            road.extend(clipped_cells(field,angle,route.pitch,start,phase,joint,colors))
            if not border.is_empty:
                road.extend(clipped_cells(border,angle,(.78,route.width+1.),start-1.,phase,.005,(EDGE,),True))
        if not road:
            raise ValueError(f"道路几何没有可用块件 {route.id}")
        sections.append({"id":route.id,"name":route.name,"style":route.style,"support_codes":list(route.codes),
                         "width_m":route.width,"pitch_m":list(route.pitch),"domain":mapping(reserved),
                         "support_domain_area_m2":reserved.area,"cells":road})
    return sections


def main():
    source=read(WORK/"铺石前保存索引.json")
    with np.load(WORK/"铺石前保存网格.npz") as g:
        known={r["id"][-3:]:legacy_profile(g,r) for r in source["paving_original"]}
        exclusion=obstacles(source,g)
        rows=prepare(routes(known["002"],known["004"]),g,exclusion)
    patch={"revision":"R11-PAVING-FINISH-01","baseline_scene_sha256":source["sha256"],
           "existing_stagger_calibration":known,"areas":rows}
    packed=json.dumps(patch,ensure_ascii=False,allow_nan=False,separators=(",",":")).encode("utf-8")
    (HERE/"铺排几何.json.gz").write_bytes(gzip.compress(packed,compresslevel=6,mtime=0))
    print("PAVING PLAN",[(r["id"],round(r["support_domain_area_m2"],2),len(r["cells"]),sum(x["edge"] for x in r["cells"])) for r in rows],flush=True)


if __name__=="__main__":
    main()
