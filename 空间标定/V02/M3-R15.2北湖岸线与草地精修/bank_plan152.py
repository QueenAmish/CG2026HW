"""Interpret low, continuous shoreline planting visible in the north-facing university photograph."""
import math
import numpy as np
import shapely
from shapely.geometry import Point, shape
from site152 import DATA, R151, read, write


def run():
    rng=np.random.default_rng(1521903)
    permitted=shapely.from_wkb((DATA/"草地有效范围.wkb").read_bytes())
    water=shape(read(DATA/"北湖岸线版本.geojson")["features"][2]["geometry"])
    old=read(R151/"复核/R15.1装配记录.json")["landscape"]
    trunks=[r["xyz_m"][:2] for r in old["trees"]]+[r["xyz_m"][:2] for r in old["low_palm_rows"]]
    palms=[]
    shrubs=[]
    for name,base,end,norm_sign in (("西岸",(127.112,490.682),(150.432,616.231),-1.),
                                      ("东岸",(161.583,483.845),(184.626,609.390),1.)):
        a,b=np.asarray(base),np.asarray(end)
        t=(b-a)/np.linalg.norm(b-a)
        out=norm_sign*np.array([t[1],-t[0]])
        length=np.linalg.norm(b-a)
        def pos(s,d):
            return a+t*s+out*d
        # Between tall palms the image shows irregular low, spreading clusters.
        for axis in np.arange(2.1,length-1.1,4.15):
            s=axis+rng.uniform(-.84,.84)
            xy=pos(s,rng.uniform(1.08,2.8))
            d=float(permitted.boundary.distance(Point(*xy)))
            if (not permitted.covers(Point(*xy)) or d<.52 or
                min(np.linalg.norm(xy-p) for p in trunks)<1.1):
                continue
            radius=min(rng.uniform(1.24,2.14),d+.32)
            if radius<.94: continue
            palms.append({"id":f"R152/SHORE/LOW-PALM/{len(palms)+1:03}","xy":xy.tolist(),
                          "height":round(rng.uniform(1.95,3.22),3),"radius":round(radius,3),
                          "bearing":rng.uniform(0,math.tau),"bank":name,"status":"inferred"})
            trunks.append(xy.tolist())
        for s in np.arange(.0,length,.37):
            width=3.05+.83*np.sin(s*.095)+.61*np.sin(s*.23)
            for j,d in enumerate(np.arange(.31,width,.39)):
                xx=pos(s+rng.uniform(-.135,.135),d+rng.uniform(-.105,.105))
                q=Point(*xx)
                if not permitted.covers(q):
                    continue
                front=d<.87
                wave=(.53+.20*np.sin(s*.23+d*.84)+.19*np.cos(s*.61-d*1.53))
                if rng.random()>(.79 if front else .48+.53*wave):
                    continue
                if min(np.linalg.norm(xx-tp) for tp in trunks)<.41: continue
                edge=permitted.boundary.distance(q)
                if edge<.21: continue
                if front:
                    form="runners" if rng.random()<.79 else "forb"
                    size=rng.uniform(.76,1.28)
                elif d>1.7 and wave>.45:
                    form="shrub" if rng.random()<.71 else "forb"
                    size=rng.uniform(.82,1.55)
                else:
                    form="forb" if rng.random()<.66 else "runners"
                    size=rng.uniform(.72,1.24)
                shrubs.append({"xy":xx.tolist(),"kind":form,"scale":min(size,edge/.31),
                               "bearing":rng.uniform(0,math.tau),"bank":name,"variant":int(rng.integers(0,6))})
    # Low shrubs at the curved north end are seen below the distant stone gate.
    rim=np.load(DATA/"湖岸显示装配.npz")
    for i,(pt,outer) in enumerate(zip(rim["rim_center"],rim["rim_normal"])):
        if pt[1]<610: continue
        for j in range(6):
            xy=pt+outer*(.57+j*.38+rng.uniform(-.07,.07))+rng.uniform(-.10,.10,2)
            q=Point(*xy)
            if not permitted.covers(q) or permitted.boundary.distance(q)<.26:
                continue
            if rng.random()<.19: continue
            shrubs.append({"xy":xy.tolist(),"kind":"shrub" if j>1 and rng.random()>.28 else "runners",
                           "scale":rng.uniform(.79,1.22),"bearing":rng.uniform(0,math.tau),
                           "bank":"北端","variant":int(rng.integers(0,6))})
    # A separate, low trailing stratum weaves through free spaces below the larger plants.
    # Sample it in two-dimensional world space so consecutive cap stones cannot dictate rows.
    from shapely.geometry import box
    belt=water.buffer(3.9).difference(water.buffer(.34)).intersection(permitted).intersection(box(90,499,221,637))
    for y in np.arange(499.,635.,.339):
        for x in np.arange(117.,201.,.382):
            xy=np.array([x+rng.uniform(-.145,.145),y+rng.uniform(-.135,.135)])
            q=Point(*xy)
            if not belt.covers(q): continue
            pocket=.57+.20*np.sin(xy[1]*.37+xy[0]*.71)+.13*np.cos(xy[1]*.83-xy[0]*.22)
            if rng.random()>pocket: continue
            edge=permitted.boundary.distance(q)
            if edge<.17 or min(np.linalg.norm(xy-p) for p in trunks)<.30: continue
            shrubs.append({"xy":xy.tolist(),"kind":"runners" if rng.random()<.88 else "forb",
                   "scale":min(rng.uniform(.83,1.37),edge/.29),"bearing":rng.uniform(0,math.tau),
                   "bank":"混生地被","variant":int(rng.integers(0,6))})
    write(DATA/"岸边矮棕榈与地被.json",{"source":"SYSU-BUS-NORTH-GATE-PHOTO; registered aerial; current display shore",
          "identity":"photo_estimated plant groups; individual positions inferred", "palms":palms,"understory":shrubs})
    print("bank",len(palms),len(shrubs))


if __name__=="__main__":
    run()
