"""Retire just the superseded instances, leaving the R15.2 file untouched."""
import numpy as np
import shapely as sh
from rasterio.features import rasterize
from rasterio.transform import from_origin
from project_r16 import ROOT,read,write,ROADS
from shapely.geometry import shape
from shapely.geometry.polygon import orient
import math
G=ROOT/"园林"
def main():
    s=.05
    origin=from_origin(-50,517,s,s)
    main=sh.from_wkb((G/"原片区重复绿化清退域.wkb").read_bytes())
    path=shape(read(ROADS/"路网与树根避让.geojson")["features"][0]["geometry"])
    lawn=sh.from_wkb((G/"实际草坪投影.wkb").read_bytes())
    def paint(g):
        return rasterize([(g,1)],transform=origin,out_shape=(3980,4300),dtype="uint8")
    np.savez_compressed(G/"接边根域.npz",claim=paint(main),path=paint(path.buffer(.018)),lawn=paint(lawn))
    f=next(k for k in read(G/"已核草坪与花池域.geojson")["features"] if k["properties"]["name"]=="LN-N-BED-E")
    dom=shape(f["geometry"])
    if dom.geom_type=="MultiPolygon":dom=max(dom.geoms,key=lambda a:a.area)
    rim=orient(dom.buffer(-.115,join_style="mitre").simplify(.055))
    pts=[]
    corners=list(rim.exterior.coords)
    for a,b in zip(corners,corners[1:]):
        n=math.ceil(math.dist(a,b)/.55)
        pts.extend([[(a[j]*(n-i)+b[j]*i)/n for j in range(2)] for i in range(n)])
    write(G/"岭南堂北阶东石花池.json",{"xy":pts,"bed_inside":list(rim.exterior.coords),
          "source":"岭南堂北庭东翼近照和五期航片，位置与石作分段推定","height_m":.166})
if __name__=="__main__":main()
