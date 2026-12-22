"""Extract plan traces and roof elevations from the retained 359 mesh and its original station list."""
import ast
import hashlib
import json
from pathlib import Path
import numpy as np
import shapely as sh
from shapely.geometry import LineString,Polygon

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
src=ROOT.parent/"全校高精度白模/批次17/000278_松涛园/songtao_geometry.py"
v={n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(src.read_text(encoding="utf-8-sig")).body
   if isinstance(n,ast.Assign) and n.targets[0].id in {"SOUTH_BOW","L5_SOUTH","EAST_KNEE","WEST_KNEE","EAST_POINT","WEST_POINT","NW_TOWER","NE_TOWER"}}


def curved(points,count):
    pts=np.asarray(points)
    result=[]
    for i in range(len(pts)-1):
        a,b,c,d=pts[max(0,i-1)],pts[i],pts[i+1],pts[min(len(pts)-1,i+2)]
        for t in np.arange(count)/count:
            result.append(.5*(2*b+(-a+c)*t+(2*a-5*b+4*c-d)*t*t+(-a+3*b-3*c+d)*t**3))
    return np.vstack([result,pts[-1]])


def main():
    mesh=np.load(ROOT/'工作/原件剖读.npz')
    south=curved(v['SOUTH_BOW'],4)
    terrace=curved(v['L5_SOUTH'],3)
    s=LineString(south)
    a=mesh["south-walls-p"]
    error=float(sh.distance(s,sh.points(a[:,:2])).min())
    rim=mesh["south-eaves-p"]
    out_r=sh.distance(s,sh.points(rim[:,:2]))
    crown=mesh["atrium-skylight-glass-p"]
    tri=mesh["atrium-skylight-glass-t"]
    glass=sh.union_all(sh.polygons(crown[tri,:2]))
    glass_edge=np.array(orient_poly( glass ).exterior.coords)[:-1]
    gh=[crown[np.linalg.norm(crown[:,:2]-q,axis=1).argmin(),2] for q in glass_edge]
    up=mesh["atrium-skylight-curb-p"][:,2].max()
    legacy=mesh["roof-main-plates-p"]
    top=legacy[abs(legacy[:,2]-33.09)<.001]
    nw=np.array(v['NW_TOWER'])
    ne=np.array(v['NE_TOWER'])
    nx=np.linspace(*[nw[0],ne[0]],31)
    north=np.column_stack((nx,365.4-(nx-402)**2*.0124-(nx-402)*.042))
    east=[[452.0,351.98],[446.70,328.15],[440.05,325.61],v['L5_SOUTH'][0]]
    west=[v['L5_SOUTH'][-1],[366.65,313.0],[360.65,320.4],[355.5,320.94],[350.52,331.35],[353.1,342.40]]
    corners=np.array(east+west)
    match=np.linalg.norm(corners[:,None,:]-top[None,:,:2],axis=-1).min(axis=1)
    assert max(match)<.0001 and error<.0001
    source_lights=mesh["south-tiles-p"]
    lip=source_lights[source_lights[:,2]<17.8]
    projection=sh.distance(s,sh.points(lip[:,:2]))
    back=source_lights[(source_lights[:,2]>18)&(source_lights[:,2]<18.5)]
    inside=sh.distance(s,sh.points(back[:,:2]))
    q={"source_geometry":"SYSU-SC-DRAFT-GEOM-000278-R001","source_station_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),
       "saved_primary_xy_delta_m":max(match),"old_drip_edge_m":float(np.median(projection)),
       "old_tiles_behind_wall_m":float(np.median(inside)),
       "old_skylight_curb_z":float(up),"old_open_skylight_clearance_bounds_m":[min(gh)-up,max(gh)-up],
       "north":north.tolist(),"south":south.tolist(),"terrace":terrace.tolist(),"west":west,"east":east,
       "front_w":[v["WEST_POINT"],v['NW_TOWER']],"front_e":[v["NE_TOWER"],v['EAST_POINT']],
       "side_w":[south[-1].tolist(),v["WEST_KNEE"],v["WEST_POINT"]],
       "side_e":[v["EAST_POINT"],v["EAST_KNEE"],south[0].tolist()],
       "skylight":np.column_stack((glass_edge,gh)).tolist(),"fifth_end_length_m":LineString(west).length+LineString(east).length}
    (HERE/'退台与窗弧.json').write_text(json.dumps(q,ensure_ascii=False,indent=2,default=float),encoding="utf8")
    print({k:r for k,r in q.items() if not isinstance(r,list) or len(r)<3})

def orient_poly(shape):
    from shapely.geometry.polygon import orient
    return orient(shape,sign=-1.)

if __name__=='__main__': main()
