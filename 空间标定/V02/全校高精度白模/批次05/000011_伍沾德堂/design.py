"""586 plan, evidence and a working basis tied to the frozen campus frame."""
from dataclasses import dataclass
from pathlib import Path
import json
import numpy as np
from shapely.geometry import box

from kit import Registry

ROOT=Path(__file__).resolve().parent


def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8-sig"))


INPUT=read("campus_input.json")
CAL=read("证据校准.json")
EVIDENCE=read("evidence.json")
OFFICES=EVIDENCE["room_number_evidence"]
O=np.asarray(CAL["stable_origin_xy_m"])
X=np.asarray(CAL["v_basis_world"])
Y=-np.asarray(CAL["u_basis_world"])
A,B=19.54,12.21
WALL=.42
AI,BI=A-WALL,B-WALL
C=1.64
Z={f"L{i}":CAL["display_candidate"][f"L{i}"] for i in range(1,7)}
BASE=Z["L1"]
ROOF=CAL["display_candidate"]["flat_roof_slab_z_m"]
SKY=CAL["display_candidate"]["highest_roof_sky_z_m"]
FOOT=box(-A,-B,A,B)
EVID_SITE=("WZ-01","WZ-04","WZ-05","WZ-07","V01/校园显示地形")
EVID_ARCH=("WZ-01","WZ-04","WZ-05","WZ-07","WZ-08")
EVID_IN=("WZ-02","WZ-08","WZ-09","WZ-15","WZ-16")
FOYER_LIMIT=4.89
THRESH_E=(-13.64,-17.0,7.08)
THRESH_W=(12.88,13.88)
BORE_X_C=1.15
BORE_Y_C=.33
BORE_HALF_LANG=11.20
BORE_HALF_SPAN=6.15


def local(xy):
    v=np.asarray(xy)-O
    return np.column_stack((v@X,v@Y))


def register():
    return Registry(O,X,Y)


@dataclass(frozen=True)
class Stair:
    tag: str
    direction: int
    ax: float
    side: float

    def xy(self,q,p):
        return (self.ax+self.direction*q,self.side+self.direction*p)

    def hole(self,a=0.0,b=5.82,p0=0.0,p1=3.55):
        x0,y0=self.xy(a,p0)
        x1,y1=self.xy(b,p1)
        return box(min(x0,x1),min(y0,y1),max(x0,x1),max(y0,y1))


CORES=(Stair("south",1,-11.80,-5.19),Stair("north",-1,8.95,5.19))


@dataclass(frozen=True)
class Space:
    level: str
    number: str
    title: str
    use: str
    bounds: tuple
    doors: tuple
    references: tuple
    state: str

    @property
    def id(self):
        return self.level+"-"+self.number

    def point(self,door):
        side,x,w=door
        a,b,c,d=self.bounds
        if side=="S":
            return (x,b,(0,1))
        if side=="N":
            return (x,d,(0,-1))
        if side=="W":
            return (a,x,(1,0))
        return (c,x,(-1,0))

    def as_dict(self):
        return {"id":self.id,"use":self.use,"label":self.title,"bounds_local_m":self.bounds,
                "door_rules":self.doors,"references":self.references,"source_state":self.state,
                "layout_state":"inferred"}


def estate(level,n,label,use,a,b,c,d,door,position=None,width=1.03,additional=()):
    center=((a+c)*.5 if door in {"N","S"} else (b+d)*.5) if position is None else position
    default=("WZ-08","WZ-09") if level=="L1" else ("WZ-02","WZ-15","WZ-16")
    refs=tuple(OFFICES.get(n,default))
    if n=="214":
        refs+=("WZ-11",)
    if n=="REST5":
        refs=("WZ-15",)
    status="documented" if n in OFFICES or n=="REST5" else "inferred"
    return Space(level,n,label,use,(a,b,c,d),((door,center,width),*additional),refs,status)


def tiles(level,a,b,c,d,door,manifest):
    # Typical offices varied deliberately by relative span and furniture.
    widths=np.array([row[3] for row in manifest],dtype=float)
    cuts=a+(c-a)*np.r_[0,np.cumsum(widths)/widths.sum()]
    return [estate(level,n,t,u,float(lo),b,float(hi),d,door,width=1.12 if u in {"meeting","restroom"} else 1.04)
            for (n,t,u,_),lo,hi in zip(manifest,cuts,cuts[1:])]


def offices(*numbers):
    return [(n,f"{n} 办公与教学答疑","office",width)
            for n,width in zip(numbers,(1.0,.94,1.06,1.08,.95,1.,1.03,1.07,1.,.95))]


def other(level):
    return {
        "L3":(("302","309","310","312","314"),("315","316","319","321","322")),
        "L4":(("402","404","405","406","409","410"),("412","413","414","416","418","421")),
        "L5":(("502","503","504","508","509"),("514","516","519","521")),
        "L6":(("605","606","607"),("609","610","618")),
    }[level]


def floor_schedule():
    rows={}
    l="L1"
    rows[l]=[
        *tiles(l,-AI,C,-3.16,BI,"S",[
            ("103","103 研究生项目及教务支持","service",1.25),
            ("105","105 教务管理服务","service",1.19),
            ("109","109 校友与合作行政","admin",1.22),
            ("OPS","学务与档案阅件","records",1.08)]),
        estate(l,"W-INFO","来访接待和复印","service",-.24,C,3.13,BI,"S"),
        estate(l,"PRINT","设备及打印间","work",3.13,5.19,10.53,BI,"S",9.77),
        *tiles(l,10.53,C,AI,BI,"S",[("OFF","行政工作间","admin",1.1),("WC","公共卫生间","restroom",1.0)]),
        estate(l,"S-SEC","值班与日常接待","security",-AI,-BI,-13.47,-C,"N",width=1.18),
        estate(l,"ARCH","楼梯侧档案室","records",-13.47,-BI,-5.98,-5.19,"N",-12.65),
        estate(l,"AUX","绿窗边临时问询","service",-5.98,-BI,-FOYER_LIMIT,-C,"N",-5.41,.83),
        *tiles(l,FOYER_LIMIT,-BI,AI,-C,"N",[
            ("CONSULT","服务办公室","service",1.0),("COOP","交流行政组","admin",1.1),("ST","会议家具备品","records",.85)]),
    ]
    l="L2"
    rows[l]=[
        *tiles(l,-AI,C,3.13,BI,"S",[
            ("201","201 国际关系办公室","service",1.25),("205","205 教学答疑","office",1.09),
            ("210","210 教学答疑","office",1.12),("VISIT","交流项目洽谈","meeting",1.24),
            ("W-OPS","教务配套","work",.91)]),
        estate(l,"STORE","接待资料与设备","records",3.13,5.19,10.53,BI,"S",9.76),
        *tiles(l,10.53,C,AI,BI,"S",[("MEET","讨论和活动准备","meeting",1.18),("WC","卫生间","restroom",1.0)]),
        estate(l,"214","214 会议／党员活动室","conference",-AI,-BI,-13.55,-C,"N",-17.42,1.05,
               additional=(("N",-14.81,1.02),)),
        estate(l,"PRINT","会议资料、备椅","records",-13.47,-BI,-5.98,-5.19,"N",-12.66),
        *tiles(l,-5.98,-BI,AI,-C,"N",[
            ("INTER","短会与访客","meeting",1.43),("PROGRAM","项目行政","admin",1.1),
            ("COUNTER","研学阅件","office",1.0),("E-ADMIN","公用办公","service",1.16),
            ("SUPPLY","办公备品","records",.9)]),
    ]
    for l in ("L3","L4","L5","L6"):
        west,east=other(l)
        wc=("WC","公共卫生间","restroom",1.0)
        office_rows=offices(*west)
        if l=="L5":
            office_rows.insert(3,("REST5","五楼休息室","lounge",1.57))
        elif l=="L6":
            office_rows.insert(2,("ARCHIVE","教学资料与报告归档","records",1.28))
            office_rows.insert(1,("GROUP","课后小型讨论","meeting",1.25))
        rooms=tiles(l,-AI,C,3.13,BI,"S",office_rows)
        rooms.append(estate(l,"ST","楼梯末端资料设备","records",3.13,5.19,10.53,BI,"S",9.77))
        rooms.extend(tiles(l,10.53,C,AI,BI,"S",[("LAB","教学材料和文印","work",1.05),wc]))
        east_codes=offices(*east)
        n,t,u,k=east_codes.pop(0)
        rooms.append(estate(l,n,t,u,-AI,-BI,-13.47,-C,"N"))
        rooms.append(estate(l,"TOOL","近梯检修及材料柜","work",-13.47,-BI,-5.98,-5.19,"N",-12.66))
        if l in {"L3","L4","L5"}:
            east_codes.insert(2,("REVIEW","教师共同备课与访客","meeting",1.19))
            east_codes.append(("LIB","阅读材料柜","records",1.03))
        else:
            east_codes.insert(1,("PLAN","教研备课","office",1.12))
            east_codes.insert(2,("LIGHT","顶层共享讨论与采光休息","lounge",1.68))
            east_codes.append(("TECH","设备与屋面维护准备","work",1.13))
        rooms.extend(tiles(l,-5.98,-BI,AI,-C,"N",east_codes))
        rows[l]=rooms
    return rows
