"""Local display terrain cropped to the site and blended at three entrance surfaces."""
from functools import lru_cache

from geometry import Solid, slab
from layout import BUILDING_PLATE, CORE_N, D, ENTRY, LENGTH, LEVELS

FIRST = LEVELS[0]
ENTRY_DINE = ENTRY["餐饮 101–108"]
ENTRY_STAY = ENTRY["公寓门厅"]
ENTRY_WORK = ENTRY["学术／后勤 112、113"]
CROP = (-2.15, 52.72, -1.70, 24.40)
DINER_WIDTH = (ENTRY_DINE-2.58, ENTRY_DINE+2.66)
DINER_PAD = (*DINER_WIDTH, 10.79, 16.25)
RAMP_HOME = (ENTRY_STAY-1.54, ENTRY_STAY+1.54, CORE_N, 21.50)
RAMP_WORK = (ENTRY_WORK-1.64, ENTRY_WORK+1.64, D, 17.38)
NORTHWEST_TRIM = (CROP[0], -1.30, 22.44, CROP[3])
STEP_START = 12.15
STEP_BENCH = 11.71
TREAD = 15.079
SITE_SOURCES = ("G01", "F03", "F07")

class Terrain:
    def __init__(self, building, data):
        self.triangles=[]
        for indices in data["faces"]:
            verts=[]
            for j in indices:
                x,y,z=data["vertices"][j]
                dx,dy=x-building.origin[0],y-building.origin[1]
                u=dx*building.u[0]+dy*building.u[1]
                v=dx*building.v[0]+dy*building.v[1]
                verts.append((u,v,z))
            bounds=extent(verts)
            if intersect(bounds,CROP):
                self.triangles.append((bounds,verts))

    @lru_cache(maxsize=256)
    def grade(self,u,v):
        for bounds,verts in self.triangles:
            a,b,d,e=bounds
            if not a-1e-8<=u<=b+1e-8 or not d-1e-8<=v<=e+1e-8:
                continue
            (ax,ay,az),(bx,by,bz),(cx,cy,cz)=verts
            den=(by-cy)*(ax-cx)+(cx-bx)*(ay-cy)
            if abs(den)<1e-11:
                continue
            alpha=((by-cy)*(u-cx)+(cx-bx)*(v-cy))/den
            beta=((cy-ay)*(u-cx)+(ax-cx)*(v-cy))/den
            gamma=1-alpha-beta
            if min(alpha,beta,gamma)>=-1e-7:
                return alpha*az+beta*bz+gamma*cz
        raise ValueError(f"V01 terrain sample outside the crop U={u:.3f}, V={v:.3f}")


def extent(polygon):
    x,y,_=zip(*polygon)
    return min(x),max(x),min(y),max(y)


def intersect(a,b):
    return a[0]<b[1] and a[1]>b[0] and a[2]<b[3] and a[3]>b[2]


def clip(points, ax, cut, sense):
    if not points:
        return []
    out=[]
    p=points[-1]
    p_ok=sense*(p[ax]-cut)>=-1e-9
    for q in points:
        q_ok=sense*(q[ax]-cut)>=-1e-9
        if q_ok!=p_ok:
            frac=(cut-p[ax])/(q[ax]-p[ax])
            out.append(tuple(a+(b-a)*frac for a,b in zip(p,q)))
        if q_ok:
            out.append(q)
        p,p_ok=q,q_ok
    return out


def put_top(mesh,polygon,material):
    if len(polygon)<3:
        return
    area=sum(p[0]*q[1]-q[0]*p[1] for p,q in zip(polygon,polygon[1:]+polygon[:1]))
    if abs(area)<1e-9:
        return
    mesh.face(polygon if area>0 else polygon[::-1],material)


def build_underlay(terrain,building):
    holes=[*BUILDING_PLATE,RAMP_HOME,RAMP_WORK,DINER_PAD,NORTHWEST_TRIM]
    x0,x1,y0,y1=CROP
    xs=sorted({x0,x1,*[x for a,b,_,_ in holes for x in (a,b)]})
    ys=sorted({y0,y1,*[y for _,_,a,b in holes for y in (a,b)]})
    cells=[(a,b,c,d) for a,b in zip(xs,xs[1:]) for c,d in zip(ys,ys[1:])
           if not any(lo<(a+b)/2<hi and bottom<(c+d)/2<top for lo,hi,bottom,top in holes)]
    mesh=Solid()
    for cell in cells:
        left,right,bottom,top=cell
        for bounds,tri in terrain.triangles:
            if intersect(bounds,cell):
                poly=clip(clip(clip(clip(tri,0,left,1),0,right,-1),1,bottom,1),1,top,-1)
                put_top(mesh,poly,"site")
    building.add("SITE.v01-cut","冻结三角面裁片",mesh,"site","site",state="documented",sources=("G01",),walk="support")
    return len(mesh.faces)


def closed_patch(xs,ys,height):
    mesh=Solid()
    for i,(a,b) in enumerate(zip(xs,xs[1:])):
        for j,(c,d) in enumerate(zip(ys,ys[1:])):
            quad=[(a,c,height(a,c)),(b,c,height(b,c)),(b,d,height(b,d)),(a,d,height(a,d))]
            put_top(mesh,quad[:3],"paving")
            put_top(mesh,[quad[0],quad[2],quad[3]],"paving")
            for k,is_outer in enumerate((j==0,i==len(xs)-2,j==len(ys)-2,i==0)):
                if is_outer:
                    p,q=quad[k],quad[(k+1)%4]
                    mesh.face([p,q,(q[0],q[1],q[2]-.12),(p[0],p[1],p[2]-.12)],"cut")
    return mesh


def ramp(terrain,building,key,bounds,center,land_len):
    x0,x1,v0,v1=bounds
    inner=.92
    land_v=v0+land_len
    end=terrain.grade(center,v1)
    xs=[x0,center-inner,center,center+inner,x1]
    vs=[v0,land_v,*[land_v+(v1-land_v)*i/4 for i in range(1,5)]]
    def top(u,v):
        base=terrain.grade(u,v)
        fraction=max(0,min(1,(v-land_v)/(v1-land_v)))
        core=FIRST+(end-FIRST)*fraction
        weight=max(0,min(1,(min(u-x0,x1-u))/(min(center-x0,x1-center)-inner)))
        if v < v0+.015:
            # The whole threshold connects to the first-floor lintel wall and platform.
            return FIRST if abs(u-center)<=inner else base
        if v >= v1 - .0001:
            return base
        return base+(core-base)*weight
    mesh=closed_patch(xs,vs,top)
    building.add("SITE."+key+".ramp","缓坡、肩部接合及门前平台",mesh,"site","site",walk="support",sources=SITE_SOURCES)
    route=[(center,v,top(center,v)) for v in reversed(vs)]
    far=v1+.55
    return [(center,far,terrain.grade(center,far)),*route]


def restaurant(terrain,building):
    lo,hi=DINER_WIDTH
    landing=slab(((lo,hi,D,STEP_BENCH),),(),14.782,FIRST,"concrete")
    building.add("SITE.restaurant.landing","食堂入口独立石平台",landing,"site","site",walk="support",state="photo_estimated",sources=SITE_SOURCES)
    step=slab(((lo,hi,STEP_BENCH,STEP_START),),(),14.795,TREAD,"concrete")
    building.add("SITE.restaurant.tread","食堂外台阶踏面",step,"site","site",walk="support",state="photo_estimated",sources=SITE_SOURCES)
    tread_end=DINER_PAD[3]
    xs=[lo,lo+.60,ENTRY_DINE,hi-.60,hi]
    vs=[STEP_START,12.41,13.1,14.0,15.1,tread_end]
    def top(u,v):
        base=terrain.grade(u,v)
        trim=(v-STEP_START)/(tread_end-STEP_START)
        center_grade=14.907+(terrain.grade(ENTRY_DINE,tread_end)-14.907)*trim
        weight=max(0,min(1,(min(u-lo,hi-u))/.60))
        return base+(center_grade-base)*weight
    mesh=closed_patch(xs,vs,top)
    building.add("SITE.restaurant.apron","石阶铺装前坪",mesh,"site","site",walk="support",sources=SITE_SOURCES)
    route=[(ENTRY_DINE,v,top(ENTRY_DINE,v)) for v in reversed(vs[:-1])]
    far=tread_end+.45
    return [(ENTRY_DINE,far,terrain.grade(ENTRY_DINE,far)),*route,
            (ENTRY_DINE,(STEP_START+STEP_BENCH)/2,TREAD),
            (ENTRY_DINE,(STEP_BENCH+D)/2,FIRST)
            ]


def build_site(building,data):
    terrain=Terrain(building,data)
    number=build_underlay(terrain,building)
    public={
        "housing":ramp(terrain,building,"housing",RAMP_HOME,ENTRY_STAY,1.14),
        "academic":ramp(terrain,building,"academic",RAMP_WORK,ENTRY_WORK,.94),
        "restaurant":restaurant(terrain,building),
    }
    fixed=(("west-foot",-0.42,4.65),("north-west-foot",4.9,D+.4),("north-east-foot",46.10,D+.42),
           ("east-foot",LENGTH+.48,5.53),("south-west-foot",6.16,-.5),
           ("south-center-foot",25.4,-.48),("south-east-foot",48.04,-.44))
    for key,u,v in fixed:
        building.site_contact(key,(u,v,terrain.grade(u,v)))
    for name,route in public.items():
        building.site_contact(name+"-threshold",route[-1] if name=="restaurant" else route[-2])
    building.site_report={
        "basis_ids":list(SITE_SOURCES),"frozen_terrain_underlay_triangles":number,
        "crop_local_uv_m":list(CROP),"northwest_trim_uv_m":list(NORTHWEST_TRIM),"entry_ramps":{k:{"local_xyz":v} for k,v in public.items()},
        "wall_foot_samples_local":[{"id":key,"uv_m":[u,v],"frozen_z_m":terrain.grade(u,v)} for key,u,v in fixed],
        "pedestrian_display_surface_policy":"现有地形裁片与入口肩部补片在同坐标衔接。脚点只登记实际显示位置。",
        "neighbor_condition":"与104、106保存网格在单独接边回读中复核。",
    }
    return public


