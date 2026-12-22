"""Infill the canopy corridor seen between the C rotunda and 586, inside the frozen campus cut."""
import numpy as np,shapely as sh
from shapely.geometry import Point,shape
import math,random
from project_r16 import *
from survey_r16 import Mesh
from collections import Counter
from PIL import Image
from scipy.ndimage import gaussian_filter
from rasterio.features import rasterize
from rasterio.transform import from_origin

G=ROOT/"园林"
def main():
    approval=read(REVIEW/"接缝复查白模预审.json")
    assert approval["passed"] and approval["scene_sha256"]==digest(ROOT/"北湖西侧岭南学院_接缝复查白模R16.blend")
    existing=read(G/"首轮树位.json")
    grass=sh.from_wkb((G/"实际草坪投影.wkb").read_bytes())
    clip=shape(read(R09/"冻结空间索引.json")["terrain_clip_local_xy"])
    available=grass.intersection(clip).buffer(-.75)
    sh.prepare(available)
    shape0=read(WORK/"整坡支承索引.json")
    with np.load(WORK/"西缘支承.npz") as d:
        k=["a08","a09","a10","a11","a12","a13","a14"]
        v=np.vstack([d[n] for n in k])
        labels=np.concatenate([np.repeat(shape0["surfaces"][int(n[1:])]["k"],len(d[n])) for n in k])
    sampler=Mesh(v)
    with np.load(G/"乔木净空查询R16.npz") as cache:
        d={k:cache[k] for k in ("origin","step","building","root")}
    def dist(x,y,what):
        a,b=np.floor((np.array([x,y])-d["origin"])/float(d["step"])).astype(int)
        return float(d[what][b,a])
    # Site image control by small canopy groups. No new road is inferred at the north crop.
    patches=[("FS-EDGE",[(44.4,489.35,10.9),(51.6,491,13.5),(58,490,11.9),(62,493.8,9.7),(68,495.8,11.3),(75.,496.,13.9)]),
             ("FS-C-WALK",[(58.8,482,14.7),(67.,481.,11.1),(58.7,474.5,13.8),(66.1,475.45,15.3),
                           (53.8,470,9.2),(57.4,464.8,12.5),(63.8,461.6,10.4),(54.,455.,13.9),(61.4,452.6,15.4),
                           (52.8,448.8,9.7),(60.9,442.1,13.3),(63.4,434.3,11.2)]),
             ("LN-GATE-TREES",[(123.,421.4,11.2),(145.1,422.,12.8),(118.6,416.2,9.2),(149,415.7,10.3)])]
    occupied=[q["root_xyz_m"][:2] for q in existing["trees"]+existing["retained_trees"]]
    added=[];rejected=[];rng=random.Random(160647)
    for name,spots in patches:
        for j,(x,y,h) in enumerate(spots):
            best=None
            for i in range(160):
                theta=i*2.39996
                px=round(x+.253*math.sqrt(i)*math.sin(theta),4);py=round(y+.253*math.sqrt(i)*math.cos(theta),4)
                if not sh.contains_xy(available,px,py) or dist(px,py,'root')<1.03 or dist(px,py,'building')<2.02:continue
                if min(math.hypot(px-a,py-b) for a,b in occupied)<3.92:continue
                if min(math.hypot(px-a,py-b) for a,b in ((57.65,433.45),(60.2,446.8),(126.3,417.7),(139.,415.45)))<2.4:continue
                checks=np.array([[px,py],[px+.25,py],[px-.25,py],[px,py+.25],[px,py-.25]])
                z,ids=sampler.sample(checks)
                if min(ids)<0 or np.ptp(z)>.205:continue
                score=math.hypot(px-x,py-y)+np.ptp(z)*3.4-.16*min(dist(px,py,"root"),2.5)
                if best is None or best[0]>score:best=(score,px,py,z[0],ids[0],float(1./np.sqrt(1+((z[1]-z[2])/.5)**2+((z[3]-z[4])/.5)**2)))
            if best is None:rejected.append([name,j,x,y]);continue
            _,px,py,z,ix,nz=best;occupied.append([px,py])
            bearing=rng.uniform(0,360)
            lean=rng.uniform(.20,.86);a=math.radians(bearing)
            ori="airy" if h<10 else "broadleaf" if j%3==0 else "camphor"
            f=[round(h*rng.uniform(.312,.393),2),round(h*rng.uniform(.241,.333),2)]
            ident="R16/TREES/"+name+"-"+str(j+1).zfill(2)
            row=dict(id=ident,zone=name,habit=ori,height_m=h,crown_radii_m=f,crown_bearing_deg=bearing,lean_m=lean,dbh_m=round(h*rng.uniform(.029,.041),3),
                     seed=16404001+len(added)*491,feature_tree=False,crown_base_above_root_m=h*.42,
                     root_xyz_m=[px,py,float(z)],root_exclusion_radius_m=.78,crown_center_xy_m=[px+.34*lean*math.cos(a),py+.34*lean*math.sin(a)],
                     root_to_keepout_distance_m=dist(px,py,'root'),ground_component=str(labels[ix]),ground_normal_z=nz,
                     evidence=["AIR","CAD21","WB2017","WB2022","WB2025"] if name!="LN-GATE-TREES" else ["LN-NORTH-2024","AIR"],
                     evidence_state="inferred",root_placement_basis="林冠空隙、院路与校界内可用地面，未确定实测树干",relative_location=[px,py])
            added.append(row)
    existing["trees"].extend(added)
    moved=[]
    for q in existing["trees"]:
        x,y,h=q["root_xyz_m"]
        if 38<x<55.26 and 437<y<460.:
            z,idx=sampler.sample(np.array([[x,y]]))
            if idx[0]!=-1 and abs(z[0]-h)>.0001:
                moved.append([q["id"],h,float(z[0])]);q["root_xyz_m"][2]=float(z[0])
    existing["counts_by_habit"]=dict(Counter(t["habit"] for t in existing["trees"]))
    existing["counts_by_zone"]=dict(Counter(t["zone"] for t in existing["trees"]))
    existing["source_support_sha256"]=shape0["source"]=approval["scene_sha256"]
    existing["source_support_archive_sha256"]=digest(WORK/"西缘支承.npz")
    write(WORK/"西缘支承索引.json",shape0)
    write(G/"乔木根位与冠幅R16.json",existing)
    # The hedge follows the diagonal edge inside the actual clipped terrain. No off-site fill.
    raw=G/"低植布置.json";old=G/"首轮低植.json"
    if not old.exists():write(old,read(raw))
    low=read(old);original=len(low["rows"])
    exclusions=sh.union_all([Point(x,y).buffer(.58) for x,y in occupied])
    core=grass.difference(exclusions).buffer(-.23)
    sh.prepare(core)
    for x in np.arange(33.,77.2,.315):
        for j in range(5):
            px=x+rng.uniform(-.11,.11);py=477.003+.18725*x-.7-j*.35+rng.uniform(-.12,.12)
            if not sh.contains_xy(core,px,py) or dist(px,py,'root')<.30:continue
            kind="shelter" if j in (0,1) and rng.random()<.67 else "shrub" if j<3 else rng.choice(["hedge","broad","fern"])
            scale=rng.uniform(.79,1.07) if j>1 else rng.uniform(1.04,1.36)
            low["rows"].append([px,py,kind,scale,rng.uniform(0,6.28),rng.randrange(6),"FS-NORTH-LINE"])
    for q in added:
        x,y,_=q["root_xyz_m"]
        for i in range(34):
            a=rng.uniform(0,math.tau);radius=rng.uniform(.92,3.67)
            px=x+math.cos(a)*radius;py=y+math.sin(a)*radius
            if not sh.contains_xy(core,px,py) or dist(px,py,'root')<.42:continue
            name=rng.choice(["litter","twig","fern","broad","broad","sedge","shrub"])
            low["rows"].append([px,py,name,rng.uniform(.46,.91),a,rng.randrange(6),q['zone']])
    write(raw,low)
    initial=G/"首轮短草.npz"
    if not initial.exists():initial.write_bytes((G/"短草连续分布.npz").read_bytes())
    with np.load(initial) as samples:
        keep=np.ones(len(samples["xy"]),bool)
        for row in added:
            keep&=np.linalg.norm(samples["xy"]-row["root_xyz_m"][:2],axis=1)>(.48+.6*samples["radius"])
        np.savez_compressed(G/"短草连续分布.npz",**{k:samples[k][keep] for k in samples.files})
    mask=G/"短草根层与环境分区.png";first=G/"首轮草底.png"
    if not first.exists():first.write_bytes(mask.read_bytes())
    img=np.array(Image.open(first))
    for t in added:
        x,y,z=t["root_xyz_m"];rx,ry=t["crown_radii_m"]
        j,i=np.mgrid[:201,:201];left=round((x+50.)*10)-100;top=round((517-y)*10)-100
        patch=img[top:top+201,left:left+201]
        f=np.hypot((j-100)/(ry*10),(i-100)/(rx*10))
        patch[:,:,1]=np.maximum(patch[:,:,1],np.uint8(220*np.clip(1.0-f**2*.74,0,1)))
        patch[:,:,0]=np.minimum(patch[:,:,0],np.uint8(255*np.clip((np.hypot(j-100,i-100)-3.8)/2.9,0,1)))
    Image.fromarray(img).save(mask)
    write(REVIEW/"西廊补植清单.json",{"trees":len(added),"extra":[q["id"] for q in added],"rejected":rejected,"low":len(low["rows"])-original,
                                  "reseated":moved,"reserved_core":int(sum(~keep)),"base":"M2/R09 actual clip","air_dates":["2017-01-25","2022-09-24","2025-04-02"]})
    p=read(REVIEW/"林下与草皮布置.json")
    p.update({"basis":approval["scene_sha256"],"roots":len(existing["trees"]),"planned_understory":len(low["rows"]),
              "turf_mask_sha256":digest(mask),"new_z_source":digest(WORK/"西缘支承.npz")})
    write(REVIEW/"林下与草皮布置.json",p)
    print(len(added),rejected,"new herbs",len(low["rows"])-original,moved)
if __name__=="__main__":main()
