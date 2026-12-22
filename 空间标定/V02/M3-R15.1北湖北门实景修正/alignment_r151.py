"""Plot the traced support over the reprojected image for internal alignment."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection
import numpy as np
from PIL import Image
import shapely
from shapely.geometry import shape
from project_r151 import EXTENT, R09, R15, WORK, read

dir=WORK/"影像"
image=np.asarray(Image.open(dir/"北湖至北门配准.png"))
info=read(WORK/"R15真实表面索引.json")["surfaces"]
data=np.load(WORK/"R15真实表面三角组.npz")
frozen=read(R09/"冻结空间索引.json")

def lines(g):
    if g.geom_type=="Polygon":
        yield np.array(g.exterior.coords)
        for h in g.interiors:
            yield np.array(h.coords)
    elif hasattr(g,"geoms"):
        for p in g.geoms: yield from lines(p)

for name,bounds in [("北湖底图",(67,470,220,650)),("牌坊底图",(80,623,265,753)),("南部底图",(125,425,377,635)),("滨江底图",(-69,620,412,754))]:
    l,b,r,t=bounds
    fig,ax=plt.subplots(figsize=(13.,13.*(t-b)/(r-l)),dpi=120)
    ax.imshow(image,extent=(EXTENT[0],EXTENT[2],EXTENT[1],EXTENT[3]))
    for row in frozen["mass_outlines"]:
        g=shape(row["shape"])
        if g.intersects(shapely.box(l,b,r,t)): ax.add_collection(LineCollection(list(lines(g)),colors="#c8ac73",linewidths=.6))
    for item in frozen["water"]:
        g=shape(item["geometry_local"])
        if g.intersects(shapely.box(l,b,r,t)): ax.add_collection(LineCollection(list(lines(g)),colors="#43cae9",linewidths=1.15))
    for k,s in info.items():
        key=s["id"]
        c=None
        if key=="R15/NORTH/PLAZA-BEARING-DECK": c="#fff793"
        if key=="R15/CONTEXT/GROUND": c="#51e5bd"
        if key=="R15/CONTEXT/NORTH-LAKE": c="#c3fbfd"
        if key=="local-frozen-land-display-contact-and-entry-transition": c="#ffbc91"
        if key.startswith("R15/ROAD/"): c="#ff6e7c"
        if key.startswith("R15/CITY/GROUND/"): c="#a2bcfb" if s["role"]!="soft" else "#63cf83"
        if not c or s["level"]==-1 or key=="R15/CITY/GROUND/city_ground": continue
        t0=data[k]
        if key=="R15/ROAD/NATIVE-GROUND":
            t0=t0[np.isin(data[k+"_material"],[1,4,5,6])]
        xy=t0[:,:,:2]
        if not len(xy): continue
        g=shapely.union_all(shapely.make_valid(shapely.polygons(xy)),grid_size=.015)
        ax.add_collection(LineCollection(list(lines(g)),colors=c,linewidths=.7))
    for f in read(R15/"北门/室内地表保护域.geojson")["features"]:
        ax.add_collection(LineCollection(list(lines(shape(f["geometry"]))),colors="#ff8cca",linewidths=1.05))
    ax.set(xlim=(l,r),ylim=(b,t),xticks=np.arange(np.ceil(l/10)*10,r,10),yticks=np.arange(np.ceil(b/10)*10,t,10))
    ax.grid(color="white",alpha=.19,lw=.7)
    fig.savefig(dir/(name+".png"),bbox_inches="tight",pad_inches=.14)
    plt.close(fig)
