"""Read orthophoto and R13 physical ground in the same V01 local coordinates."""

import json
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap
import numpy as np
from PIL import Image
from pyproj import Transformer
import shapely as sh
from shapely.geometry import box, shape


HERE=Path(__file__).resolve().parent
V02=HERE.parents[1]
R11=V02/"M3-松园湖白模复核R11"
R09=V02/"M3-核心区步行接合R09"
WORK=HERE/"取证暂存"
REF=R11/"道路复核/取证暂存"
ORIGIN=(734809.8384190148,2556389.1946327644)
sys.dont_write_bytecode=True
sys.path.insert(0,str(R11/"道路"))
from audit_ground import Mesh


SOIL={0,5,10,13,19,31,42,46,52,71,99,120,130,142}
VIEWS={"W":(343.,378.,389.,482.),
       "E":(465.,495.,375.,468.),
       "J":(248.,457.,277.,401.),
       "K":(290.,368.,275.,342.)}


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def lineage():
    return read(WORK/"道路保存网格索引.json")


class Ortho:
    def __init__(self,which="google"):
        self.which=which
        if which=="campus_esri":
            ref=R11/"北广场/取证暂存"
            meta=read(ref/"航图像素对应.json")
            self.scale=meta["pixel_size_m"]
            self.pt=np.array(meta["origin_3857"])
            self.file=ref/meta["image"]
        else:
            meta=read(REF/"ortho-index.json")[which]
            self.scale=meta["scale_mercator"]
            self.pt=np.array([meta["x"],meta["y"]])
            self.file=REF/f"ortho-{which}.jpg"
        self.eps=Transformer.from_crs(3857,32649,always_xy=True)
        self.reverse=Transformer.from_crs(32649,3857,always_xy=True)

    def pixels(self,xy):
        p=np.array(self.reverse.transform(xy[...,0]+ORIGIN[0],xy[...,1]+ORIGIN[1])).T
        return (p-self.pt)/[self.scale,-self.scale]-.5

    def world(self,pix):
        points=self.pt+(np.asarray(pix)+.5)*[self.scale,-self.scale]
        result=np.array(self.eps.transform(points[...,0],points[...,1])).T-ORIGIN
        return result

    def image(self,x,y):
        xx,yy=np.meshgrid(x,y)
        p=self.pixels(np.column_stack((xx.ravel(),yy.ravel())))
        img=np.asarray(Image.open(self.file).convert("RGB"))
        xi=np.clip(np.round(p[:,0]).astype(int),0,img.shape[1]-1)
        yi=np.clip(np.round(p[:,1]).astype(int),0,img.shape[0]-1)
        rgba=np.column_stack([img[yi,xi],255*np.all((p>=0)&(p<=[img.shape[1]-1,img.shape[0]-1]),axis=1)]).astype(np.uint8)
        return rgba.reshape((*xx.shape,4))


class Surface:
    def __init__(self,data,inventory):
        xyz=[]
        codes=[]
        mat=[]
        g=[]
        for i,rec in enumerate(inventory["ground"]):
            key=rec["array"]
            triangles=data[key+"_triangles"]
            xyz.append(triangles)
            codes.append(data[key+"_codes"])
            mat.extend(np.array(rec["materials"])[data[key+"_materials"]].tolist())
            g.extend([i]*len(triangles))
        self.triangles=np.concatenate(xyz)
        self.code=np.concatenate(codes)
        self.material=np.asarray(mat)
        self.carrier=np.asarray(g)
        self.mesh=Mesh(self.triangles)

    def sample(self,xy):
        z,idx=self.mesh.sample(xy)
        return z,idx

    def road_class(self,idx):
        codes=self.code[idx]
        material=self.material[idx]
        state=np.ones(len(idx),dtype=np.int32)
        state[np.isin(codes,list(SOIL))]=2
        stone=(np.char.find(material,"花岗岩")>=0)|(np.char.find(material,"石板")>=0)|np.isin(codes,[123,211,212,202])
        state[stone]=3
        state[np.isin(codes,[2,9])|(np.char.find(material,"沥青")>=0)]=4
        state[idx<0]=0
        return state


def bounds_xy(view,step):
    xa,xb,ya,yb=view
    x=np.arange(xa,xb+step*.1,step)
    y=np.arange(ya,yb+step*.1,step)
    xx,yy=np.meshgrid(x,y)
    return x,y,np.column_stack((xx.ravel(),yy.ravel()))


def select_roads(view):
    data=read(R09/"冻结空间索引.json")
    rect=box(view[0],view[2],view[1],view[3])
    out=[]
    for road in data["roads"]:
        line=shape(road["geometry_local"])
        if line.intersects(rect):
            out.append((road["osm_id"],road["name"],line.intersection(rect)))
    return out


def draw(source):
    for key,view in VIEWS.items():
        ortho=Ortho("campus_esri" if key in {"J","K"} else "google")
        x,y,pts=bounds_xy(view,.15)
        _,idx=source.sample(pts)
        layer=source.road_class(idx).reshape(len(y),len(x))
        fig,axes=plt.subplots(1,2,figsize=(12.6,9.5),layout="constrained")
        axes[0].imshow(ortho.image(x,y),origin="lower",extent=view,interpolation="nearest")
        palette=ListedColormap(("#efe7d7","#d8cbb0","#7fa55e","#d99c5d","#4f6d93"))
        axes[1].imshow(layer,origin="lower",extent=view,cmap=palette,vmin=0,vmax=4,interpolation="nearest")
        for i,a in enumerate(axes):
            a.grid(color="white" if not i else "#6d7776",alpha=.40,lw=.55)
            a.set_xlabel("V01 east X (m)")
            a.set_ylabel("V01 north Y (m)")
            a.set_title(("Archival orthophoto", "R13 class: pale hard · soil · stone · asphalt")[i])
            for oid,name,line in select_roads(view):
                g=[line] if line.geom_type=="LineString" else line.geoms if line.geom_type=="MultiLineString" else []
                for q in g:
                    a.plot(*q.xy,color="#ffec82" if i==0 else "#242334",ls="--",lw=.65,alpha=.83)
        fig.savefig(WORK/f"{key}_ground_audit.png",dpi=155)
        plt.close(fig)


if __name__=="__main__":
    with np.load(WORK/"道路保存网格.npz") as f:
        source=Surface(f,lineage())
    draw(source)
    for key,view in VIEWS.items():
        print(key,[(i,name,round(g.length,2)) for i,name,g in select_roads(view)])
