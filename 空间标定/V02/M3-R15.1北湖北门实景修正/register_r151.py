"""Reproject archived public imagery into project metres for private visual review."""
import math
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
from pyproj import Transformer
from scipy.ndimage import map_coordinates

from project_r151 import EXTENT, ORIGIN, WORK, digest, read


def register():
    directory=WORK/"影像"
    records=read(directory/"影像元数据.json")["tiles"]
    xs,ys=zip(*[row["xyz"][:2] for row in records])
    x_min,y_min=min(xs),min(ys)
    source=np.zeros((256*(max(ys)-y_min+1),256*(max(xs)-x_min+1),3),np.uint8)
    source_mask=np.zeros(source.shape[:2],bool)
    for row in records:
        x,y,z=row["xyz"]
        assert z==19 and digest(directory/row["file"])==row["sha256"],row["file"]
        with Image.open(directory/row["file"]) as photo:
            left,top=(x-x_min)*256,(y-y_min)*256
            source[top:top+256,left:left+256]=np.asarray(photo.convert("RGB"))
            source_mask[top:top+256,left:left+256]=True
    x0,y0,x1,y1=EXTENT
    w,h=round((x1-x0)*4),round((y1-y0)*4)
    xx,yy=np.meshgrid(x0+(np.arange(w)+.5)/4,y1-(np.arange(h)+.5)/4)
    sx,sy=Transformer.from_crs(32649,3857,always_xy=True).transform(xx+ORIGIN[0],yy+ORIGIN[1])
    radius=math.pi*6378137
    size=256*2**19
    col=(sx+radius)/(2*radius)*size-256*x_min-.5
    row=(radius-sy)/(2*radius)*size-256*y_min-.5
    assert map_coordinates(source_mask,(row,col),order=0,mode="constant").all(), "missing source tile"
    rgb=np.stack([map_coordinates(source[:,:,i],(row,col),order=1,mode="nearest") for i in range(3)],axis=2)
    Image.fromarray(rgb).save(directory/"北湖至北门配准.png")
    points=read(WORK/"R15真实表面索引.json")["trees"]
    with open(sys.argv[1],"w",encoding="utf-8") if len(sys.argv)>1 else open(directory/"复核记录.txt","w",encoding="utf-8") as f:
        for name,bounds,step in [
            ("全区",EXTENT,25),("学人馆和北湖",(62,470,213,638),10),
            ("北门与滨江",(78,625,268,753),10),("园北路西段",(73,465,245,654),10),
            ("园北路东段",(211,425,396,647),10),("滨江西段",(-69,627,153,751),10),
            ("滨江东段",(223,632,412,752),10)]:
            l,b,r,t=bounds
            fig,ax=plt.subplots(figsize=(12,12*(t-b)/(r-l)),dpi=117)
            ax.imshow(rgb,extent=(x0,x1,y0,y1),origin="upper")
            ax.set(xlim=(l,r),ylim=(b,t),xticks=np.arange(math.ceil(l/step)*step,r,step),yticks=np.arange(math.ceil(b/step)*step,t,step))
            ax.grid(color="white",alpha=.26,lw=.7)
            fig.savefig(directory/(name+"_米制.png"),bbox_inches="tight",pad_inches=.14)
            for tree in points:
                x,y,z=tree["xyz_m"]
                if l<x<r and b<y<t:
                    ax.add_patch(plt.Circle((x,y),tree["radius_m"],fill=False,color="#ff9f43",linewidth=.9))
                    ax.plot(x,y,linestyle="",marker="+",color="#ffd26c",markersize=4)
            fig.savefig(directory/(name+"_旧树冠.png"),bbox_inches="tight",pad_inches=.14)
            plt.close(fig)
            f.write(f"{name} {bounds}\n")
    print(len(records),rgb.shape)


if __name__=="__main__":
    register()
