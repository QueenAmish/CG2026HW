"""Profile sections normal to each separate local site's outer edge at 14 cm maximum intervals."""
import shapely as sh
from shapely.geometry import shape
import numpy as np
from project_r16 import *
from survey_r16 import Mesh
from plan_links_r16 import footprint
from shapely.geometry.polygon import orient

def perimeter(tri):
    g=footprint(tri).buffer(.002).buffer(-.002).simplify(.001)
    segments=[]
    for p in sh.get_parts(g):
        if p.area<.02:continue
        coords=np.asarray(orient(p).exterior.coords)
        for x,y in zip(coords,coords[1:]):
            v=y-x;l=np.linalg.norm(v)
            if l<.006:continue
            n=max(1,int(np.ceil(l/.14)))
            for t in (np.arange(n)+.5)/n:segments.append([*(x+t*v),v[1]/l,-v[0]/l,l/n])
    return np.array(segments)

def survey():
    z=np.load(WORK/"衔接支承.npz")
    desc=read(WORK/"衔接支承索引.json")["surfaces"]
    indoor=sh.union_all([shape(f["geometry"]) for f in read(BUILD/"室内地表保护域.geojson")["features"]]).buffer(.015)
    other=Mesh(z["a12"])
    result={};samples={}
    for num in [8,9,10,11,13,14,21,22]:
        k=f"a{num:02d}"
        tri=z[k];own=Mesh(tri)
        seg=perimeter(tri)
        xy=seg[:,:2];offset=seg[:,2:4]
        a,_=own.sample(xy-.016*offset)
        vals=np.array([other.sample(xy+t*offset)[0] for t in (.016,.15,.48,1.,1.8,3.,5.,8.)]).T
        ok=np.isfinite(a)&np.isfinite(vals[:,0])&~sh.contains_xy(indoor,*(xy+.016*offset).T)
        diff=(a[ok]-vals[ok,0]);sel=seg[ok]
        samples[k]=np.column_stack((sel,a[ok],vals[ok]))
        if len(sel)==0:continue
        result[k]={"name":desc[num]["k"],"samples":len(sel),"length_m":sel[:,-1].sum(),
                   "over_03m":sel[abs(diff)>.03,-1].sum(),"over_20cm":sel[abs(diff)>.20,-1].sum(),
                   "over_50cm":sel[abs(diff)>.50,-1].sum(),"min_max":(min(diff),max(diff))}
        print(k,len(sel),np.round([result[k][f] for f in ("length_m","over_03m","over_20cm","over_50cm")]+[min(diff),max(diff)],2))
        if np.max(abs(diff))>.15:
            for i in (np.argmin(diff),np.argmax(diff)):
                print(np.round(samples[k][i],2))
    np.savez_compressed(REVIEW/"外缘两侧与远端原始断面.npz",**samples)
    write(REVIEW/"建筑自带场地边界差.json",result)
if __name__=="__main__":survey()
