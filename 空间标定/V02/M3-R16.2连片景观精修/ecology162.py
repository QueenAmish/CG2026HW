"""Common, reproducible canopy, damp soil, ground pressure and path-edge fields for the saved R16.1 area."""
from project162 import *
from collections import Counter
import numpy as np
import shapely as sh
from shapely.geometry import Polygon,shape
from PIL import Image
from rasterio.features import rasterize
from rasterio.transform import from_origin
from scipy.ndimage import gaussian_filter,maximum_filter,distance_transform_edt,binary_erosion
from scipy.spatial import cKDTree
X0,Y0,X1,Y1=-64.,260.,504.,756.
STEP=.2
NX=round((X1-X0)/STEP);NY=round((Y1-Y0)/STEP)
G=(NY,NX)
def loc(p):
    return np.clip(((Y1-p[:,1])/STEP).astype(int),0,NY-1),np.clip(((p[:,0]-X0)/STEP).astype(int),0,NX-1)
def mask(x):
    return rasterize([(x,1)],out_shape=G,transform=from_origin(X0,Y1,STEP,STEP),dtype="uint8")
def cloud(seed,s):
    rng=np.random.default_rng(seed)
    coarse=rng.uniform(0,1,(int(NY/s)+2,int(NX/s)+2)).astype("f")
    return np.array(Image.fromarray(coarse).resize((NX,NY),Image.Resampling.BICUBIC))
def save(a,n):
    Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8)).save(DATA/(n+".png"))
def run():
    s=read(WORK/'草簇索引.json');z=np.load(WORK/'草簇.npz')
    raw=read(WORK/"乔木索引.json")
    lawn=np.zeros(G,bool);land=np.zeros(G,bool)
    for t in s:
        xy=z[t["token"]][:,:2];r,c=loc(xy);land[r,c]=True
        if not t['key'].startswith('R13'):continue
        active=np.zeros(G,np.uint8);active[r,c]=1
        n={"p00":1,"p01":3,"p02":2,"p03":1,"p04":1}[t["token"]]
        lawn|=maximum_filter(active,n)>0
    for file in (R152/"场地数据/草地有效范围.wkb",R16/"园林/实际草坪投影.wkb"):
        lawn|=mask(sh.from_wkb(file.read_bytes()))>0
    lawn|=land
    wet=np.zeros(G,np.uint8)
    ring=np.load(R152/"场地数据/湖岸显示装配.npz")['rim_center']
    wet|=mask(Polygon(ring))
    for f in read(V02/"M3-核心区步行接合R09/冻结空间索引.json")["water"]:
        if f["osm_id"]!="way/291549766":wet|=mask(shape(f['geometry_local']))
    tree_list=[];shade=np.zeros(G,'f');collar=np.zeros(G,'f');churn=np.zeros(G,'f')
    for t in raw:
        x,y,h=t["root"];p=t['profile']
        kind=p.get("form") or p.get("plant_form") or p.get("display_shape") or p.get("habit","")
        height=float(p.get("height_m",p.get("r152_display_height_m",p.get("display_height_m",t["bounds"][1][2]-h))))
        if height<2.15 or not (X0<x<X1 and Y0<y<Y1) or kind in ("hedge","dark_hedge"):continue
        palm=any("FROND" in c for c in t['children']) or kind in ('palm','fan')
        a=p.get("target_crown_radii_m",p.get("crown_radii_m",None))
        if not a:a=[np.clip((t["bounds"][1][i]-t["bounds"][0][i])*.5,1.,9.1) for i in (0,1)]
        rx,ry=np.clip(a[:2],1.0,11.2);radius=float(p.get("dbh_m",np.clip(height*.032,.19,.64)))
        rad=max(rx,ry)*1.4
        row=round((Y1-y)/STEP);col=round((x-X0)/STEP);n=int(rad/STEP)+1
        l=max(0,col-n);r=min(NX,col+n+1);b=max(0,row-n);f=min(NY,row+n+1)
        j,i=np.mgrid[b:f,l:r];dx=X0+(i+.5)*STEP-x;dy=Y1-(j+.5)*STEP-y
        dist=np.hypot(dx,dy);ang=np.arctan2(dy,dx);turn=np.deg2rad(p.get("crown_bearing_deg",x+y))
        u=(dx*np.cos(turn)+dy*np.sin(turn))/rx;v=(-dx*np.sin(turn)+dy*np.cos(turn))/ry
        cover=np.clip(1.-np.sqrt(u*u+v*v)*.79+.07*np.sin(ang*4+x),0,1)
        shade[b:f,l:r]+=cover*(.50 if palm else 1.28)
        loss=radius*(1.22+.23*np.sin(ang*4.0+y)+.15*np.cos(ang*7.+x))
        collar[b:f,l:r]=np.maximum(collar[b:f,l:r],np.clip(1-(dist-loss)/(.58+1.05*radius),0,1))
        tree_list.append([x,y,h,rx,ry,height,radius,kind,t['id']])
    shade=np.clip(gaussian_filter(shade,.93),0,1)
    # Bare root centres should not be classed as worn walk edges.
    filled=lawn|(collar>.27)
    verge=distance_transform_edt(filled).astype("f")*STEP
    wetdist=distance_transform_edt(wet==0).astype("f")*STEP
    damp=np.exp(-wetdist/2.84)
    s1=cloud(29113,28);s2=cloud(432,7);s3=cloud(285,2.2)
    traffic=np.exp(-verge/.61)*(.10+.80*s1+.32*s2)
    # A low dry border is not a continuous band. Shade, traffic and roots all modulate soil exposure.
    gap=np.clip(collar*.84+traffic*.5+shade*(.06+.14*s1)+.17*s2+.27*s3-.165,0,1)
    gap=np.where((collar>.12)|lawn,gap,0.)
    # A metre-space reference for ageing. Where no ground sample is reliable rely on component profiles.
    tree_index=cKDTree(np.array([q[:2] for q in tree_list]))
    shade=np.clip(shade*(.87+.18*s2),0,1)
    gr=gaussian_filter(lawn.astype("f"),.48)
    save(np.dstack([shade,damp,np.clip(gap,0,1)]),"树荫水分与露土")
    save(np.dstack([np.clip(traffic,0,1),gr,s1*.53+s2*.47]),"通行压力与草缘")
    tarr=np.load(WORK/"场地.npz");points=[]
    for q in read(WORK/"地表索引.json"):
        k=q["token"]
        if q["kind"] not in ("soil","city") or k not in tarr:continue
        pts=tarr[k].reshape(-1,3)
        points.append(pts[::2])
    pts=np.concatenate(points);pts=pts[np.isfinite(pts).all(1)]
    h=np.zeros(G,'f');count=np.zeros(G,'f')
    a,b=loc(pts);np.add.at(h,(a,b),pts[:,2]);np.add.at(count,(a,b),1)
    h/=np.maximum(count,1.)
    nearest=distance_transform_edt(count==0,return_distances=False,return_indices=True)
    floor=gaussian_filter(h[tuple(nearest)],2.2)
    Image.fromarray(np.uint16(np.clip((floor+10.)/48.,0.,1.)*65535.)).save(DATA/"接地参考高程.png")
    results={};out={};bonus=[];rng=np.random.default_rng(162416)
    for spec in s:
        tok=spec['token'];xyz=z[tok];xy=xyz[:,:2];y,x=loc(xy)
        sp=shade[y,x];w=damp[y,x];edge=traffic[y,x];m=gap[y,x];coarse=s1[y,x];v=s2[y,x]
        seed=rng.random(len(x));sun=1.-sp
        idx=np.zeros(len(x),int)
        idx[(sun>.45)&(coarse+.3*v>.745)]=1
        idx[(sp>.39)&(coarse+.21*v>.24)]=2
        idx[(w>.215)&(edge<.53)]=3
        idx[(edge>.50)|(m>.52)]=4
        idx[(m>.72)|(seed<np.clip((m-.38)*.52,0,.32))]=5
        height=np.clip((.91+.26*(v-.5)+.23*(coarse-.5)+.22*(seed-.5))*(1-.42*m),.53,1.28)
        variety=rng.integers(0,4,len(x));morph=4*idx+variety
        out[tok+"_kind"]=idx.astype('i');out[tok+"_variant"]=morph.astype('i')
        out[tok+"_growth"]=height.astype('f')
        out[tok+"_gap"]=m.astype("f")
        out[tok+"_tint"]=np.clip(.31*coarse+.22*v+.22*sp+.13*w+.12*seed,0,1).astype("f")
        results[spec['key']]=np.bincount(idx,minlength=6).tolist()
        # Scatter only in the interior of already fitted patches. New geometry is seated later.
        if tok not in ("p01","p02","p05","p08"):continue
        size=.21 if tok=="p02" else .34
        chance=np.clip((.018+.18*sp+.225*m+.10*w)*(.55+.72*v),.01,.64)
        keep=np.where((rng.random(len(x))<chance)&(edge<.46)&(w<.9)&(gr[y,x]>.79))[0]
        pts=xy[keep].copy()
        d=tree_index.query(pts)[0]
        for j in np.where(d>.33)[0]:
            n=keep[j];kind=int(idx[n])
            r=float(rng.random());style=(0 if kind in (0,1) else 1 if kind==2 else 2 if kind==3 else 3)
            if r<.22+.42*m[n]:style=3
            bonus.append([*map(float,pts[j]),style,int(rng.integers(0,6)),float(rng.uniform(.52,1.14))*size/.34,float(rng.uniform(0,6.28318))])
    np.savez_compressed(DATA/"草地分组.npz",**out,extra=np.array(bonus,'f'))
    write(DATA/"乔木环境输入.json",tree_list)
    write(CHECK/"地被分区.json",{"extent_m":[X0,Y0,X1,Y1],"cell_m":STEP,"strata":["向阳细叶","开敞阔叶草","树下匍匐草本","亲水长叶","低剪与受踩草缘","疏草与裸土"],
        "fields":results,"counts":np.sum(list(results.values()),axis=0),"soil_candidates":len(bonus),
        "shade_anchors":len(tree_list),"scope":"a continuous appearance field, plant forms inferred"})
    print("soil",len(bonus),"forms",np.sum(list(results.values()),axis=0),flush=True)
if __name__=='__main__':run()
