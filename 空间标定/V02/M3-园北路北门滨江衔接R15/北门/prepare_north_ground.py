"""Fit the frozen R07 plaza footprint to the fixed R15 interfaces."""

import json
from math import ceil
from pathlib import Path

import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
import shapely as sh
from shapely.geometry import LineString, Polygon


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R07=V02/"M3-北门广场精修R07"
NORTH_Z=3.46
SOUTH_LINK=np.asarray([[179.7344867,645.0947209,2.5698764],
                       [181.44566790387034,644.7704486995935,2.5594290],
                       [183.1396013,644.3727180,2.5489915]])
MAX_CHORD=.66


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def ease(values):
    t=np.clip(values,0,1)
    return t*t*(3-2*t)


class Grade:
    def __init__(self,north_edge,footprint):
        self.center=SOUTH_LINK[1,:2]
        self.across=SOUTH_LINK[-1,:2]-SOUTH_LINK[0,:2]
        self.across/=np.linalg.norm(self.across)
        self.into=np.array((-self.across[1],self.across[0]))
        self.stations=(SOUTH_LINK[:,:2]-self.center)@self.across
        self.north_edge=north_edge
        minx,miny,maxx,maxy=footprint.bounds
        with np.load(R07/"精修后连续地表.npz") as ref:
            v=ref["vertices"]
            use=(v[:,0]>=minx-3)&(v[:,0]<=maxx+3)&(v[:,1]>=miny-3)&(v[:,1]<=maxy+3)
            pts=v[use]
        _,idx=np.unique(pts[:,:2],axis=0,return_index=True)
        pts=pts[idx]
        self.shape=LinearNDInterpolator(pts[:,:2],pts[:,2],fill_value=np.nan)
        self.fallback=NearestNDInterpolator(pts[:,:2],pts[:,2])

    def original(self,xy):
        p=np.asarray(xy,np.float64).reshape(-1,2)
        z=self.shape(p)
        missing=np.isnan(z)
        z[missing]=self.fallback(p[missing])
        return z

    def __call__(self,xy):
        p=np.asarray(xy,np.float64).reshape(-1,2)
        z=self.original(p)
        across=(p-self.center)@self.across
        into=(p-self.center)@self.into
        wanted=np.interp(across,self.stations,SOUTH_LINK[:,2])
        off=np.maximum(0.,np.maximum(across-self.stations[-1],self.stations[0]-across))
        south=ease(1-np.maximum(into-.04,0)/3.0)*ease(1-off/1.25)
        z+=south*(wanted-z)
        delta=np.asarray(self.north_edge[1])-np.asarray(self.north_edge[0])
        diff=p-np.asarray(self.north_edge[0])
        dd=np.abs(diff[:,0]*delta[1]-diff[:,1]*delta[0])/np.linalg.norm(delta)
        north=ease(1-dd/3.4)
        return z+north*(NORTH_Z-z)


def densify(chain):
    result=[]
    for a,b in zip(chain,chain[1:]):
        a,b=np.asarray(a),np.asarray(b)
        count=max(1,ceil(np.linalg.norm(b-a)/MAX_CHORD))
        result.extend(tuple(a+(b-a)*n/count) for n in range(count))
    return [*result,tuple(chain[-1])]


def mesh_in_polygon(outline):
    curve=Polygon(outline)
    x0,y0,x1,y1=curve.bounds
    x,y=np.meshgrid(np.arange(x0,x1,MAX_CHORD),np.arange(y0,y1,MAX_CHORD))
    tiles=sh.box(x.ravel(),y.ravel(),x.ravel()+MAX_CHORD,y.ravel()+MAX_CHORD)
    parts=sh.get_parts(sh.constrained_delaunay_triangles(sh.intersection(tiles,curve)))
    result=[]
    for p in parts:
        if p.is_empty or p.area<1e-9:
            continue
        result.append(list(sh.orient_polygons(p).exterior.coords)[:3])
    raw=np.around(np.asarray(result),7)
    vertices,idx=np.unique(raw.reshape(-1,2),axis=0,return_inverse=True)
    return vertices,idx.reshape(-1,3)


def main():
    plan=read(R07/"北门广场地形与铺装.json")
    frozen=plan["plaza_raw"]["coordinates"][0]
    west,east=SOUTH_LINK[0,:2].tolist(),SOUTH_LINK[-1,:2].tolist()
    # Adopt the road stage's fixed toe at the local two-centimetre closure.
    outline=[*frozen[:7],east,frozen[7],west,*frozen[8:]]
    side={"north":frozen[:2],"east":frozen[1:6],"south":outline[5:12],"west":frozen[9:]}
    footprint=Polygon(outline)
    grade=Grade(side["north"],footprint)
    vertices,faces=mesh_in_polygon(outline)
    world=np.column_stack((vertices,grade(vertices)))
    np.savez_compressed(HERE/"北门广场地表三角.npz",vertices=world,faces=faces,
                        road_interface=SOUTH_LINK)
    edges={}
    for name,line in side.items():
        xy=densify(line)
        edges[name]=np.column_stack((xy,grade(xy))).round(7).tolist()
    for vertex in SOUTH_LINK:
        point=LineString(outline).interpolate(LineString(outline).project(sh.Point(vertex[:2])))
        if sh.distance(point,sh.Point(vertex[:2]))>.012:
            raise RuntimeError("Road interface drifted away from the frozen plaza boundary")
    out={"surface":"北门上盖广场地面，独立白模显示面","coordinate_system":"V01 EPSG:32649 米制工程坐标",
         "vertical_status":"工程显示标高，未取得测绘","extent_xy_m":list(footprint.bounds),
         "edge_points_xyz_m":edges,"road_interface_xyz_m":SOUTH_LINK.tolist(),
         "npz":"北门广场地表三角.npz","triangle_count":len(faces),"surface_area_m2":footprint.area}
    (HERE/"广场四周接口.json").write_text(json.dumps(out,ensure_ascii=False,indent=2),encoding="utf-8")
    print("R15 plaza plane",len(vertices),len(faces),footprint.area,flush=True)
    for label,rows in edges.items():
        z=np.asarray(rows)[:,2]
        print(label,len(rows),float(z.min()),float(z.max()),flush=True)


if __name__=="__main__":
    main()
