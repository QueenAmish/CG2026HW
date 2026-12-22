"""Procedural ground paint from the actual registered walk, lamp, tree and bed domains."""
from project_r16 import *
import numpy as np,shapely as sh
from shapely.geometry import shape,Point
from rasterio.features import rasterize
from rasterio.transform import from_origin
from PIL import Image
from scipy.ndimage import gaussian_filter
G=ROOT/"园林"
D=ROOT/"西廊近景R16.1"
DATA=D/"参数"

def main():
    trees=read(G/"乔木根位与冠幅R16.json")["trees"]
    beds=read(G/"已核草坪与花池域.geojson")["features"]
    lawn=sh.from_wkb((G/"实际草坪投影.wkb").read_bytes())
    hard=shape(read(ROADS/"路网与树根避让.geojson")["features"][1]["geometry"])
    clip=shape(read(R09/"冻结空间索引.json")["terrain_clip_local_xy"])
    step=.05;rows=3980;cols=4300
    pic=np.zeros((rows,cols),np.float32)
    blocked=hard.union(sh.union_all([shape(g["geometry"]) for g in beds if g["properties"]["name"]=="CHAO"])).buffer(.075)
    def mask(x):return rasterize([(x,1)],out_shape=(rows,cols),transform=from_origin(-50,517,step,step),dtype="uint8")
    forbidden=mask(blocked)
    for t in trees:
        x,y,z=t["root_xyz_m"]
        r=t["root_exclusion_radius_m"]
        j=round((517.-y)/step);i=round((x+50.)/step)
        n=round((r+1.05)/step)
        y0=max(0,j-n);y1=min(rows,j+n);x0=max(0,i-n);x1=min(cols,i+n)
        iy,ix=np.mgrid[y0:y1,x0:x1]
        a=np.arctan2(j-iy,ix-i)
        seed=t["seed"]%58
        d=np.hypot(ix-i,iy-j)*step
        skin=r*(.80+.21*np.sin(a*3+seed)+.09*np.cos(a*7+seed*.5)+.065*np.sin(d*8.1-a*4))
        local=np.clip((skin+.64-d)/.77,0.,1.)**1.35
        pic[y0:y1,x0:x1]=np.maximum(pic[y0:y1,x0:x1],local)
    cover=np.zeros((rows,cols,3),np.uint8)
    cover[:,:,0]=np.uint8(np.clip(gaussian_filter(pic,.7)*255,0,255))
    cover[:,:,1]=np.uint8(np.clip(gaussian_filter(mask(lawn).astype(np.float32),.96)*255.,0,255))
    cover[:,:,2]=np.uint8(255*forbidden)
    Image.fromarray(cover).save(DATA/"根冠与路侧保留域.png")
    # Mixed tall shrubs along the terminal garden edge, never in the uncovered off-site background.
    pos=np.array(read(DATA/"控制断面与裁边.json")["actual_edge_xyz"])
    veg=[]
    rnd=np.random.default_rng(1601531)
    coords=np.array([t["root_xyz_m"][:2] for t in trees])
    reserve=blocked.union(sh.union_all([Point(*xy).buffer(.61) for xy in coords]))
    ok=clip.difference(reserve).buffer(-.285)
    sh.prepare(ok)
    for i,(x,b,z) in enumerate(pos):
        if i%3:continue
        for j in range(3):
            px=x+(-.23,.20,.05)[j]+rnd.uniform(-.22,.22)
            py=b-(.82+j*.84+rnd.random()*.39+.35*np.sin(.22*x+j))
            if not sh.contains_xy(ok,px,py):continue
            h=(3.12,2.23,1.02)[j]*(.93+.08*np.sin(.55*x)+.06*np.sin(.9*x)+rnd.uniform(-.14,.22))
            if 64<x<70:h*=.84
            if j==2 and rnd.random()<.21:continue
            veg.append([px,py,float(h),int(rnd.integers(0,6)),float(rnd.uniform(0,6.283))])
    write(DATA/"西廊尽端混合灌丛.json",{"status":"inferred","basis":"air 2017/2022/2025 canopy band, not a surveyed boundary hedge",
        "shrubs":veg,"foot_count":len(veg),"outside_campus":sum(not sh.contains_xy(clip,x,y) for x,y,*_ in veg)})
    print('R161 bank',len(veg))
if __name__=='__main__':main()
