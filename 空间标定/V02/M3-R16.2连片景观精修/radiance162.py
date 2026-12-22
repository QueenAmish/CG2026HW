"""Read actual linear luminance to normalize four HDRI conditions. Read-only captures."""
from pathlib import Path
import sys,bpy,numpy as np,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from project162 import *
z=[]
for row in read(DATA/"天光来源.json")+[dict(name='day',path=str(next(V02.glob("M3-*/**/partly_cloudy_4k.hdr"))))]:
    path=ROOT/"天空"/row['path']
    img=bpy.data.images.load(str(path))
    W,H=img.size;raw=np.empty(W*H*4,'f')
    img.pixels.foreach_get(raw);a=raw.reshape(H,W,4)
    lum=np.dot(a[:,:,0:3].astype('f'),np.array([.2126,.7152,.0722],'f'))
    med=lum[int(H*.59):].mean()
    # Integrate the sky only, excluding below horizon and the direct solar disc.
    elev=np.arange(H//2,H)[:,None]*180/H-90
    weight=np.cos(np.radians(elev))*np.sin(np.radians(elev))
    vals=lum[H//2:]
    j,i=np.unravel_index(np.argmax(vals[elev[:,0]>4.]),vals[elev[:,0]>4.].shape);j+=np.where(elev[:,0]>4.)[0][0]
    tops=vals[elev[:,0]>5.]
    mean=float((np.minimum(vals,np.quantile(tops,.991))*weight).sum()/(W*weight.sum()))
    out={"name":row['name'],"diffuse_mean":mean,"zenith":float(vals[-1,:].mean()),
             "mid":float(np.median(tops)),"baseline":float(np.quantile(tops,.991)),"peak":float(tops.max()),
             "disc_xy":[round(float(i/W),6),round(float(.5+j/H),6)],"file":path.name,"sha":digest(path)}
    z.append(out);print(row['name'],mean,out["peak"],out["disc_xy"])
    bpy.data.images.remove(img)
write(DATA/"HDR辐亮度统计.json",z)
