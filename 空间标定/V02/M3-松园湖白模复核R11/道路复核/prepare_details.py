"""Trace the clearly readable road details and clip only the real R09 fringe terrain."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path

import numpy as np
from pyproj import Transformer
from shapely.geometry import LineString, Polygon, box
from shapely import constrained_delaunay_triangles, union_all


HERE=Path(__file__).resolve().parent
R09=HERE.parents[1]/"M3-核心区步行接合R09"
WORK=HERE/"取证暂存"
ORIGIN=(734809.8384190148,2556389.1946327644)
SOURCE=R09/"接地网格/精修后连续地表.npz"


def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def write(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")


def digest(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()


def plan():
    meta=load(WORK/"ortho-index.json")["google"]
    forward=Transformer.from_crs(3857,32649,always_xy=True)

    def v01(p):
        px,py=p
        factor=meta["scale_mercator"]
        a,b=forward.transform(meta["x"]+(px+.5)*factor,meta["y"]-(py+.5)*factor)
        return [round(a-ORIGIN[0],5),round(b-ORIGIN[1],5)]

    def segment(a,b,w):
        return {"pixel_endpoints":[list(a),list(b)],"endpoints_xy_m":[v01(a),v01(b)],"width_m":w}

    west=[]
    for y in (429,432,436,439,442,445,449,452,455,459,462,465,468):
        offset=(y-429)*.070
        west.append(segment((250.0-offset,y+.30),(257.6-offset,y+.65),.328))
    east=[]
    for x in (634,638,641,644,647,651,654,657,660):
        slope=(x-634)*.101
        east.append(segment((x+.5,653.3+slope),(x-.6,673.4+slope),.362))
    west_spur=[segment((202.2,437.7),(234.4,440.4),.106),segment((235.35,431.5),(234.4,440.4),.117),
               segment((211.65,430.55),(210.8,438.25),.101)]
    west_bay=[segment((251.2,501.7),(249.6,518.0),.105),segment((251.2,501.7),(258.3,502.4),.104),
              segment((249.6,518.0),(256.5,518.5),.109)]
    e_bay=[segment((659.4,604.3),(656.1,626.8),.109),segment((659.4,604.3),(667.0,605.3),.106),
           segment((656.1,626.8),(663.4,628.0),.107),segment((667.0,605.3),(663.4,628.0),.103)]
    w_p=[[(190.8,424.2),(218.0,424.8),(235.9,424.25),(248.4,428.5),(250.0,453.5),(241.0,460.1),(218.2,456.1),(190.2,451.6)],
         [(260.0,397.),(282.,398.5),(276.30,510.2),(270.83,566.45),(266.25,594.5),(244.24,593.23),
          (242.84,575.31),(246.2,527.1),(246.84,485.8),(247.4,466.4),(244.8,457.2),(246.9,429.4),(255.2,417.4)]]
    e_p=[[(630.6,649.1),(666.7,651.1),(665.3,681.0),(628.1,681.3)],
         [(649.7,601.0),(669.2,603.6),(666.6,629.8),(648.6,628.2)],
         [(646.7,514.8),(680.25,517.2),(676.8,558.0),(672.6,604.1),(668.8,651.5),(666.3,683.4),(663.9,696.8),
          (631.68,695.1),(634.65,668.7),(638.7,622.38),(642.5,562.6)]]
    w_shape=union_all([Polygon([v01(x) for x in p]) for p in w_p]).buffer(0)
    e_shape=union_all([Polygon([v01(x) for x in p]) for p in e_p]).buffer(0)
    entry=Polygon([(373.22,449.50),(378.57,449.05),(379.23,457.14),(373.75,457.41)]).difference(w_shape)
    west_turns=[]
    raw_curves=[[(224.,425.75),(248.5,430.3),(254.8,421.0),(257.,408.9)],
                [(224.,459.25),(241.9,459.0),(249.9,468.8),(250.2,484.5)]]
    collars=[]
    ground_arcs=[]
    for i,controls in enumerate(raw_curves):
        a,b,c,d=np.asarray(controls)
        arc=[]
        for t in np.linspace(0.,1.,40):
            u=1.-t
            arc.append(v01(a*u**3+3*b*t*u*u+3*c*t*t*u+d*t**3))
        ground_arcs.append(arc.copy())
        if not i:
            arc=arc[::-1]
        west_turns.append({"id":"north" if not i else "south","pixel_control_points":controls,"edge_curve_xy_m":arc})
        collars.append(LineString(arc).buffer(.25,quad_segs=8))
    curb_side=union_all(collars)
    throat=[*ground_arcs[0],v01((270.4,408.9)),v01((270.4,484.5)),*ground_arcs[1][::-1]]
    w_shape=union_all([w_shape,Polygon(throat).buffer(0)]).difference(curb_side)
    surface_corners=[]
    for key,style,outline,source in (("west-observed-carriageway","asphalt",w_shape,w_p),
                                      ("east-observed-carriageway","asphalt",e_shape,e_p),
                                      ("west-gym-entrance-hard-landing","light_paver",entry,[]),
                                      ("west-T-two-verified-turn-edges","light_paver",curb_side,raw_curves)):
        clipped=[]
        for component in pieces(outline):
            for p in constrained_delaunay_triangles(component).geoms:
                t=np.asarray(p.exterior.coords[:3]);a,b=t[1]-t[0],t[2]-t[0]
                clipped.append((t if a[0]*b[1]-a[1]*b[0]>0 else t[::-1]).tolist())
        surface_corners.append({"id":key,"style":style,"orthophoto_pixel_rings":source,
                                "xy_m_rings":[list(c.exterior.coords) for c in pieces(outline)],"mask_triangles":clipped,
                                "reference_status":"photo_estimated","limit":"preserve original xyz and existing valid road classification"})
    groups=[
        {"id":"369-west-T-zebra","title":"369 西 T 口支路横道","state":"photo_estimated","visible":True,"type":"crosswalk","stripes":west,
         "evidence":["G19","AIR21","AIR24"],"coverage_note":"西向支路口，白纹按可辨条段定线。东北向主路和松涛园中央广场无此横道。"},
        {"id":"369-east-courts-zebra","title":"369 东侧球场口横道","state":"photo_estimated","visible":True,"type":"crosswalk","stripes":east,
         "evidence":["G19","AIR21"],"coverage_note":"对齐红色球道入场口与路面标线。两侧影阴影响外侧漆缘。"},
        {"id":"369-west-spur-parking-visible","title":"369 西支路侧可辨停车线","state":"photo_estimated","visible":True,"type":"parking_fragment","stripes":west_spur,
         "evidence":["G19","AIR21"],"coverage_note":"仅局部显影线段。车辆遮挡区及完整泊位数量待核。"},
        {"id":"369-west-lane-parking-visible","title":"369 西夹道可辨停车短线","state":"photo_estimated","visible":True,"type":"parking_fragment","stripes":west_bay,
         "evidence":["G19","AIR21","AIR24"],"coverage_note":"仅空处辨得的三边。遮挡区未延长。"},
        {"id":"369-east-lane-parking-visible","title":"369 东夹道可辨停车框线","state":"photo_estimated","visible":True,"type":"parking_fragment","stripes":e_bay,
         "evidence":["G19","AIR21"],"coverage_note":"选一处车间空白可辨线。属于照片估计的标线路段。"},
    ]
    profile={"revision":"R11-STREET-DETAIL-01","coordinate_frame":"V01 local EPSG:32649 metre grid",
      "ortho_google":{"source_px_origin":[meta["x"],meta["y"]],"pixel_size_3857_m":meta["scale_mercator"],
                      "original_source":"ortho-google.jpg","v01_origin_e_n_m":ORIGIN},
      "clear_line_groups":groups,"corner_paving_evidence":surface_corners,
      "low_confidence_no_geometry":[{"id":"forecourt-event-gesture","xy_m":[408.3,378.0],"state":"image concealed or event only",
                                   "basis":"2026 近片可见一条浅线；开业及航拍没有确证它是一条常设车行标线。"},
                                  {"id":"east-north-faded-parking","xy_m":[481.7,434.2],"state":"parking_occupancy_only",
                                   "basis":"航摄仅显示停靠车辆或局部裁边，具体框线未读清。"},
                                  {"id":"west-beyond-locally-supported-T","xy_m":[354.5,453.2],"state":"outside local scene",
                                   "basis":"冻结支路沿西侧场外延续。接续补到本机位边界，场外顶点保留原资料入口。"}],
      "curb":{"id":"songtao-south-low-edge","state":"photo_estimated","material":"short silver grey edging",
              "support_codes":[14,214],"runs_m":[[374.5,389.1],[396.3,415.9]],
              "terrace_outer_guesses":[[365.45,302.66],[373.70,298.65],[383.50,295.78],[396.20,293.94],[407.00,293.65],
                                         [418.70,294.68],[429.15,297.63],[437.35,302.07]],
              "source":["OPEN20","R11-06"],"decision":"用最终 R11 硬铺对草坡的实际交界逐桩定边；避开端头、路口和松涛园实际浅阶。"},
      "west_curved_curb":{"state":"photo_estimated","source":["G19","AIR21","AIR24"],"arcs":west_turns},
      "width_checks":{"west_lane_px":[[246.2,492.2],[272.0,492.7]],"east_lane_px":[[639.0,613.0],[669.0,613.8]],
                      "forecourt_depth_px":[[587.0,208.0],[580.0,290.0]],
                      "plaza_joint_status":"2026 地面实拍支持浅灰长方形错缝，R10 场地材质保留；尺寸和缝底未知。"},
      "source_images":{"G19":"https://mt1.google.com/vt/lyrs=s&x=427145&y=227546&z=19",
                       "AIR21":"https://www.bilibili.com/video/BV1Y3411i7wY/?t=474",
                       "AIR24":"https://www.bilibili.com/video/BV12mydYWE2o/?t=136.8",
                       "ACT26":"https://zdtw.sysu.edu.cn/article/6651",
                       "OPEN20":"https://news.sina.cn/gn/2020-09-29/detail-iivhuipp7204960.d.html?wm=3049_0015"}}
    for tag in ("west_lane","east_lane","forecourt_depth"):
        raw=profile["width_checks"][tag+"_px"]
        if tag=="forecourt_depth":
            # This particular trace is on the already registered 359 plaza ortho, not the 369 Google frame.
            ortho=load(HERE.parent/"北广场/取证暂存/航图像素对应.json")
            a,b=ortho["origin_3857"]; d=ortho["pixel_size_m"]
            pair=[]
            for px,py in raw:
                x,y=forward.transform(a+px*d,b-py*d)
                pair.append([x-ORIGIN[0],y-ORIGIN[1]])
        else:
            pair=[v01(p) for p in raw]
        profile["width_checks"][tag+"_photo_xy_m"]=pair
        profile["width_checks"][tag+"_photo_approx_width_m"]=float(np.linalg.norm(np.asarray(pair[1])-pair[0]))
    write(HERE/"道路细部证据与落位.json",profile)
    return profile


def pieces(g):
    if g.geom_type=="Polygon":
        if g.area:
            yield g
    elif hasattr(g,"geoms"):
        for child in g.geoms:
            yield from pieces(child)


def authentic_fringe():
    # The previously shown R11 context starts at X369/482 above Y434. The green and road patches below meet its exact boundaries.
    western=union_all([box(364.25,434.,369.,504.4),box(350.7,445.4,369.,460.4)])
    eastern=box(482.,434.,489.8,504.4)
    with np.load(SOURCE) as data:
        co,faces=data["vertices"],data["faces"]
    x=co[faces[:,:3],:2]; low=x.min(1); high=x.max(1)
    out={};plan={}
    for side,mask in (("west",western),("east",eastern)):
        a,b,c,d=mask.bounds
        check=(high[:,0]>=a)&(low[:,0]<=c)&(high[:,1]>=b)&(low[:,1]<=d)
        seen={};xyz=[];tri=[]
        for f in faces[check]:
            source=co[f[:3]]
            q=Polygon(source[:,:2])
            normal=np.cross(source[1]-source[0],source[2]-source[0])
            if q.area<1.e-8 or abs(normal[2])<1.e-9:
                continue
            slope=-normal[:2]/normal[2]
            for p in pieces(q.intersection(mask)):
                for t in constrained_delaunay_triangles(p).geoms:
                    r=np.asarray(t.exterior.coords[:3]); a1,a2=r[1]-r[0],r[2]-r[0]
                    if a1[0]*a2[1]-a1[1]*a2[0]<0:
                        r=r[::-1]
                    vi=[]
                    for px,py in r:
                        z=source[0,2]+np.dot((px,py)-source[0,:2],slope)
                        u=(round(px,6),round(py,6),round(z,6))
                        if u not in seen:
                            seen[u]=len(xyz);xyz.append(u)
                        vi.append(seen[u])
                    if len(set(vi))==3:
                        tri.append([*vi,int(f[3])])
        out[side+"_vertices"]=np.asarray(xyz)
        out[side+"_faces"]=np.asarray(tri,dtype=np.int32)
        plan[side]={"bounds_xy_m":list(mask.bounds),"points":len(xyz),"faces":len(tri)}
    target=HERE/"R09夹道真实承托.npz"
    np.savez_compressed(target,**out)
    return {"file":target.name,"sha256":digest(target),"r09_source_sha256":digest(SOURCE),"context_patches":plan}


def main():
    cli=argparse.ArgumentParser(description=__doc__);cli.parse_args()
    a=plan();a["retained_context"]=authentic_fringe()
    write(HERE/"道路细部证据与落位.json",a)
    print(a["width_checks"],a["retained_context"])


if __name__=="__main__":
    main()
