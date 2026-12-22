"""277 clinic room-by-room fitout and walkable connections."""

import math
import build124 as b

# End boundaries are scheduled separately for each level and side.
SOUTH = [
    [(5.95,"西药房","pharmacy"),(12.46,"中药房与周转","pharmacy"),(17.23,"观察与输液","observation"),
     (22.18,"处置室","treatment"),(27.44,"采样室","lab"),(33.64,"全科门诊","exam"),
     (39.03,"外科诊室","exam"),(48.12,"放射检查","imaging"),(W:=b.W-.345,"洁具及卫生间","toilet")],
    [(6.26,"口腔诊室","dentistry"),(12.62,"眼科检查","vision"),(17.39,"耳鼻喉科","scope"),
     (23.44,"皮肤科","exam"),(29.35,"中医门诊","exam"),(34.17,"理疗室","rehab"),
     (40.06,"超声检查","ultrasound"),(47.87,"检验准备","lab"),(W,"公共卫生间","toilet")],
    [(6.06,"全科复诊","exam"),(12.86,"心血管门诊","exam"),(17.21,"专家诊室","exam"),
     (23.18,"科务办公室","office"),(29.25,"小型会诊","meeting"),(34.86,"值班与记录","office"),
     (40.16,"预防保健支持","exam"),(47.56,"档案与周转","storage"),(W,"医护卫生间","toilet")],
]

NORTH = [
    [(7.72,"西楼梯间","stair"),(13.16,"门诊值班","office"),(17.25,"门厅卫生间","toilet"),
     (26.40,"挂号与北门候诊","lobby"),(32.64,"首层候诊","waiting"),(39.08,"护士站","office"),
     (45.15,"东楼梯间","stair"),(b.R,"门诊物资","storage")],
    [(7.72,"西楼梯间","stair"),(13.48,"口腔准备","lab"),(17.25,"西廊候诊","waiting"),
     (26.40,"北门楼上层候诊","waiting"),(32.64,"东廊候诊","waiting"),(39.08,"分诊记录","office"),
     (45.15,"东楼梯间","stair"),(b.R,"消毒品周转","storage")],
    [(7.72,"西楼梯间","stair"),(13.02,"职业健康访谈","office"),(17.25,"安静候诊","waiting"),
     (26.40,"医生研讨室","meeting"),(32.64,"职工休息","break"),(39.08,"医护资料室","storage"),
     (45.15,"东楼梯间","stair"),(b.R,"清洁用具间","utility")],
]

EAST_WEST = [
    [(15.28,"预防保健","exam"),(20.43,"全科辅助诊室","exam"),(b.N-.345,"门诊药品库","storage")],
    [(14.83,"口腔卫生指导","exam"),(20.92,"妇科诊室","exam"),(b.N-.345,"设备周转","storage")],
    [(15.09,"保健档案","storage"),(20.2,"健康咨询","office"),(b.N-.345,"后勤储藏","storage")],
]

EAST_EAST = [
    [(11.83,"发热分诊","exam"),(15.35,"感染咨询","exam"),(19.49,"东门门厅","passage"),
     (23.66,"换药室","treatment"),(b.N-.345,"检验用房","lab")],
    [(12.10,"康复评估","exam"),(16.28,"专科诊室","exam"),(21.23,"辅助检查","ultrasound"),
     (b.N-.345,"诊疗耗材","storage")],
    [(11.9,"医师办公室","office"),(15.88,"工作人员休息","break"),(21.0,"保健资料","storage"),
     (b.N-.345,"设备和清洁间","utility")],
]

LABELS = {
    "exam":"consultation", "pharmacy":"pharmacy", "lab":"laboratory",
    "office":"office","rehab":"rehabilitation","scope":"scope_exam","dentistry":"dentistry",
    "vision":"optometry","toilet":"toilet","passage":"circulation","lobby":"clinic_reception",
    "waiting":"waiting","stair":"stairwell","storage":"storage","imaging":"radiography",
    "observation":"observation","treatment":"treatment","ultrasound":"ultrasound",
    "break":"staff_break","meeting":"meeting","utility":"utility",
}
T = .13


def room_row(cid, lev, name, use, bounds):
    row={"id":cid,"level":b.level_group(lev),"name":name,"use":LABELS[use],"state":"inferred",
         "source_ids":["CLINIC-USE","P277-FIT"],"bounds_local_m":[round(v,3) for v in bounds],"fixture_ids":[]}
    b.ROOMS.append(row)
    return row


def room_access(row, corridor, threshold, inside):
    z=b.Z[int(row["level"][-1])-1]
    pts=[(*p,z) for p in (corridor,threshold,inside)]
    key=row["id"]+"-access"
    b.route(key,row["level"],pts,.18)
    b.ROOM_ACCESS.append({"room_id":row["id"],"path_id":key})


def partition(lev,cid,a,p,opening=None,room=None,hinge=1):
    key=b.level_group(lev)
    low=b.Z[lev]
    high=(b.Z[lev+1] if lev<2 else b.TOP)-.178
    cuts=[] if opening is None else [opening]
    frame=b.panel(cid,a,p,low,high,T,cuts,key,mat="interior_plaster",
                  sources=("CLINIC-USE","P277-FIT"))
    if opening is not None:
        b.door(cid+"-door",frame,opening,key,room=room,hinge_in=hinge,thickness=T)


class Fitment:
    def __init__(self,row,lev,bounds,side):
        self.row,self.group,self.z=row,b.level_group(lev),b.Z[lev]
        x0,x1,y0,y1=bounds
        self.cx,self.cy=(x0+x1)/2,(y0+y1)/2
        self.u,self.v,self.angle=(x1-x0,y1-y0,0.) if side=="north" else (x1-x0,y1-y0,math.pi)
        if side=="west":
            self.u,self.v,self.angle=y1-y0,x1-x0,math.pi/2
        elif side=="east":
            self.u,self.v,self.angle=y1-y0,x1-x0,-math.pi/2
        self.ca,self.sa=round(math.cos(self.angle)),round(math.sin(self.angle))
        self.depth=self.v/2
        self.side = side

    def transform(self,xyz):
        u,v,z=xyz
        return self.cx+u*self.ca-v*self.sa,self.cy+u*self.sa+v*self.ca,self.z+z

    def component(self,name,boxes,mat="equipment",kind="furniture"):
        component=self.row["id"]+"-"+name
        b.blocks(component,boxes,mat,kind,self.group,transform=self.transform,room=self.row["id"],
                 walk="obstacle",sources=("CLINIC-USE","P277-FIT"))
        self.row["fixture_ids"].append(component)

    def pipe(self,name,vertices,width,mat="metal"):
        component=self.row["id"]+"-"+name
        b.tube(component,[self.transform(v) for v in vertices],width,mat,"equipment",self.group,
               room=self.row["id"],walk="obstacle",sources=("CLINIC-USE","P277-FIT"))
        self.row["fixture_ids"].append(component)

    def cabinet(self,n,x,y,width=1.0,depth=.55,h=1.05):
        x0,x1=x-width/2,x+width/2
        y0,y1=y-depth/2,y+depth/2
        t=.04
        pieces=[(x0,x0+t,y0,y1,.066,h),(x1-t,x1,y0,y1,.066,h),
                (x0,x1,y0,y1,0,.066),(x0+t,x1-t,y0,y1,h-.047,h),
                (x0+t,x1-t,y1-t,y1,.065,h-.047)]
        for i in range(3):
            zh=.072+i*(h-.08)/3
            pieces.append((x0+t,x1-t,y0+.014,y1-t,zh,zh+t*.78))
        self.component(n,pieces,"interior_trim")

    def table(self,n,x,y,width=1.25,depth=.63,height=.76):
        x0,x1=x-width/2,x+width/2
        y0,y1=y-depth/2,y+depth/2
        dims=[(x0,x1,y0,y1,height-.036,height)]
        dims.extend((u-.028,u+.028,v-.028,v+.028,0,height-.036)
                    for u in (x0+.07,x1-.07) for v in (y0+.063,y1-.063))
        self.component(n,dims,"interior_trim")

    def chair(self,n,x,y,turn=1):
        yb=y+turn*.203
        dims=[(x-.212,x+.212,y-.211,y+.211,.405,.457),
              (x-.208,x+.208,yb-.030,yb+.030,.452,.842)]
        dims += [(u-.020,u+.020,v-.020,v+.020,0,.413)
                 for u in (x-.164,x+.164) for v in (y-.158,y+.158)]
        self.component(n,dims,"fabric")

    def bench(self,n,x,y,seats=3):
        segments=[]
        support=[]
        for i in range(seats):
            u=x+(i-(seats-1)/2)*.514
            segments += [(u-.238,u+.238,y-.22,y+.241,.42,.478),
                         (u-.243,u+.243,y+.205,y+.248,.48,.80)]
            support += [(u-.044,u+.044,y-.11,y+.171,.06,.425)]
        w=.257*seats
        support += [(x-w+.034,x+w-.035,y-.014,y+.055,.355,.42),
                    (x-w+.061,x-w+.14,y-.197,y+.246,0,.061),
                    (x+w-.14,x+w-.061,y-.197,y+.246,0,.061)]
        self.component(n+"-seats",segments,"fabric")
        self.component(n+"-base",support,"metal")

    def examination_bed(self,x,y,dental=False):
        h=.58 if dental else .73
        w=.61 if dental else .66
        a,x1=x-.5*w,x+.5*w
        length=1.65 if dental else 1.85
        d0,d1=y-.5*length,y+.5*length
        support=[(a+.045,x1-.045,y-.52,y+.50,0,.088),
                 (x-.14,x+.16,y-.39,y+.42,.088,h),
                 (a+.03,x1-.03,d0+.05,d1-.04,h-.055,h)]
        self.component("table-base",support,"equipment","equipment")
        if dental:
            pieces=[(a,x1,d0,y+.36,h,h+.105),(a+.064,x1-.061,y+.32,d1,h+.02,h+.18),
                    (x-.145,x+.15,d1-.04,d1+.095,h+.08,h+.222)]
        else:
            pieces=[(a,x1,d0,d1,h,h+.079),(a+.085,x1-.08,d1-.30,d1-.021,h+.079,h+.157)]
        self.component("table-upholstery",pieces,"fabric","equipment")


def furnishings(row,lev,bounds,side,use):
    f=Fitment(row,lev,bounds,side)
    u,v=f.u,f.v
    far=v*.5-.34
    left=-u*.5+.63
    right=u*.5-.64
    if use in {"lobby","waiting"}:
        if use=="lobby":
            f.table("registration-counter",left+.48,.54,1.48,.66,.99)
            f.chair("registration-seat",left+.48,1.12)
            f.component("registration-screen",[(left+.69,left+1.11,.51,.58,1.01,1.34)],"equipment_dark","equipment")
            f.bench("entry-waiting",right-.43,.91,3)
            f.bench("corridor-waiting",right-.43,-.66,3)
        else:
            f.bench("waiting",0,max(.58,far-.06),min(4,max(2,int((u-.48)/.525))))
            f.component("wayfinding-board",[(-.37,.37,far+.16,far+.188,1.19,1.771)],"sign","equipment")
        return
    if use=="toilet":
        x=left+.08
        f.component("wc-bowl",[(x-.17,x+.17,far-.57,far-.045,.02,.428),
                               (x-.193,x+.193,far-.587,far-.036,.402,.475),
                               (x-.19,x+.19,far-.105,far+.095,.41,.79)],"equipment","equipment")
        x=right-.14
        f.component("basin",[(x-.22,x+.22,far-.44,far+.09,.76,.886),
                             (x-.13,x+.13,far-.25,far-.03,0,.776),
                             (x-.243,x+.243,far+.10,far+.128,1.12,1.63)],"equipment","equipment")
        f.pipe("grab-rail",[(left-.26,far-.56,.807),(left-.29,far-.545,.807),
                           (left-.29,far-.16,.807),(left-.26,far-.144,.807)],.023)
        return
    if use in {"storage","utility","pharmacy","lab"}:
        f.cabinet("shelf",left+.14,far,width=min(1.34,u*.45),h=1.91)
        f.cabinet("casework",right-.18,far,width=min(1.37,u*.44),h=1.25 if use=="lab" else 1.82)
        if use in {"pharmacy","lab"}:
            f.table("workbench",right-.24,.23,min(1.52,u*.48),.63,.927)
            f.chair("operator-seat",right-.24,-.33,-1)
            px=right-.41
            pieces=([(px-.24,px+.24,.05,.49,.926,1.26),
                     (px-.15,px+.147,.043,.091,1.027,1.224)] if use=="lab" else
                    [(px-.21,px+.21,.19,.48,.926,1.074),(px-.145,px+.151,.23,.269,1.074,1.34)])
            f.component("analyzer" if use=="lab" else "dispensing-terminal",pieces,"equipment_dark","equipment")
        return
    if use in {"office","break","meeting"}:
        width=min(u-.58,1.57 if use=="office" else 1.72)
        x=(left+.31) if use=="office" else 0.
        y=.52 if use=="break" else .25
        f.table("desk" if use=="office" else "table",x,y,width,.69)
        f.chair("staff-seat",x+(.30 if use=="meeting" else 0),y+.63)
        f.chair("visitor-seat",x-(.30 if use=="meeting" else 0),y-.61,-1)
        if use=="meeting":
            f.chair("staff-seat-2",x-.37,y+.63)
            f.chair("visitor-seat-2",x+.37,y-.61,-1)
        f.cabinet("records",right-.08,far,width=min(.83,u*.32),h=1.60)
        if use=="office":
            f.component("monitor",[(x-.16,x+.16,y-.034,y+.11,.759,.788),
                                   (x-.034,x+.034,y+.02,y+.079,.788,.937),
                                   (x-.254,x+.254,y+.008,y+.071,.937,1.195)],"equipment_dark","equipment")
        if use=="break":
            f.bench("staff-settee",0,far-.03,min(3,max(2,int(u/.65))))
        return

    if use=="rehab":
        f.examination_bed(right-.25,.20)
        f.component("therapy-cart",[(left-.15,left+.26,.42,.89,.04,.096),
                                    (left-.15,left+.26,.42,.89,.72,.782),
                                    (left-.15,left-.108,.47,.83,.091,.725),
                                    (left+.22,left+.26,.47,.83,.091,.725),
                                    (left-.10,left+.22,.49,.84,.782,1.04)],"equipment","equipment")
        f.bench("assist-seat",left+.07,far,2)
        return

    if use in {"observation","imaging","treatment","ultrasound","dentistry","scope"}:
        x=right-.16
        f.examination_bed(x,.16,dental=(use=="dentistry"))
        if use=="observation":
            f.bench("observation-seats",left+.32,far,3)
            f.pipe("infusion-stand",[(x-.48,.48,.035),(x-.48,.48,1.86),
                                   (x-.63,.48,1.86),(x-.63,.48,1.81)],.019)
            f.component("iv-foot",[(x-.65,x-.30,.454,.51,0,.053),
                                  (x-.51,x-.452,.32,.64,0,.053)],"metal","equipment")
        if use=="imaging":
            f.component("radiography-track",[(x-.48,x+.79,far-.2,far+.052,0,.12),
                        (x+.48,x+.72,far-.18,far+.015,.12,2.54),
                        (x-.22,x+.65,far-.208,far+.006,2.15,2.43),
                        (x-.31,x+.30,far-.42,far-.07,1.89,2.23)],"equipment","equipment")
            f.table("technician-console",left+.25,far-.14)
        elif use=="dentistry":
            f.pipe("dental-light-arm",[(x-.52,.60,.075),(x-.52,.60,1.63),
                    (x-.52,.60,1.71),(x-.47,.57,1.76),
                    (x+.04,.37,1.76),(x+.12,.37,1.69)],.045)
            f.component("dental-unit",[(x-.67,x-.36,.47,.75,0,.09),
                    (x-.645,x-.392,.50,.74,.09,.83),(x-.77,x-.45,.53,.84,.83,.94),
                    (x-.05,x+.29,.28,.48,1.57,1.71)],"equipment","equipment")
            f.chair("operator-stool",left+.24,.44)
        else:
            f.cabinet("clinical-supply",left+.11,far,width=min(1.12,u*.43),h=1.41)
        if use in {"ultrasound","scope"}:
            f.component("diagnostic-console",[(x-.91,x-.45,.32,.78,0,.081),
                        (x-.83,x-.54,.4,.72,.078,.70),(x-.91,x-.46,.32,.79,.69,.81),
                        (x-.75,x-.62,.60,.67,.80,1.17),(x-.91,x-.46,.56,.63,1.13,1.46)],
                        "equipment_dark","equipment")
        return

    # General and preventive consultation rooms have room-specific cabinet and examination furniture.
    if use in {"exam","vision"}:
        f.table("consultation-desk",left+.28,.43,min(1.30,u*.45),.54)
        f.chair("clinician-seat",left+.28,1.00)
        f.chair("patient-seat",left+.28,-.23,-1)
        f.cabinet("clinical-cabinet",right-.09,far,width=min(.91,u*.36),h=1.35)
        if use=="vision":
            f.component("vision-instrument",[(right-.32,right+.27,.28,.78,0,.057),
                        (right-.12,right+.062,.44,.60,.056,.77),
                        (right-.35,right+.31,.30,.791,.74,.826),
                        (right-.22,right+.24,.39,.64,.825,1.19)],"equipment","equipment")
            f.chair("vision-seat",right-.005,-.13,-1)


def fit_main(lev, side, schedule):
    key=b.level_group(lev)
    y=b.YS if side=="south" else b.YN
    cursor=b.THICK
    for i,(end,name,use) in enumerate(schedule,1):
        code=f"{key}-{side[0].upper()}{i:02d}"
        limit=b.PYN if side=="north" and lev<2 and cursor>=b.PX0-.001 and end<=b.PX1+.001 else b.D
        y0,y1 = (b.THICK,y) if side=="south" else (y+T,limit-b.THICK)
        row=room_row(code,lev,name,use,(cursor,end,y0,y1))
        if i<len(schedule):
            if side=="south":
                partition(lev,code+"-separator",(end,b.THICK),(end,y))
            else:
                partition(lev,code+"-separator",(end,y+T),(end,b.D-b.THICK))
            next_cursor=end
        else:
            next_cursor=end

        if use=="stair":
            x0,_=b.CORES["west" if i==1 else "east"]
            center=x0+.70
        else:
            center=(cursor+end)*.5
            # North entry aisle stays on the recorded door axis.
            if use=="lobby":
                center=b.ENTRY_X

        if use!="lobby":
            width = 1.12 if use not in {"toilet","stair","waiting"} else 1.28 if use=="stair" else 1.04
            part= b.aperture(center-cursor,width,b.Z[lev],2.19,"door")
            partition(lev,code+"-corridor-wall",(cursor,y),(end,y),part,row["id"],hinge=-1 if side=="south" else 1)
        if use not in {"stair","lobby"}:
            step=-.77 if side=="south" else .75
            room_access(row,(center,b.ROUTE_Y),(center,y+T*.5),(center,y+step))
            furnishings(row,lev,(cursor,end,y0,y1),side,use)
        elif use=="lobby":
            furnishings(row,lev,(cursor,end,y0,y1),side,use)
            room_access(row,(center,b.ROUTE_Y),(center,y+T*.5),(center,y+.75))
        cursor=next_cursor


def fit_return(lev,side,schedule):
    key=b.level_group(lev)
    west = side=="west"
    x=b.XW if west else b.XE
    c=(b.XW+b.XE)/2
    low=b.D if west else b.YN
    for i,(end,name,use) in enumerate(schedule,1):
        cid=f"{key}-E{side[0].upper()}{i:02d}"
        x0,x1=(b.R+b.THICK,x-T) if west else (x,b.W-b.THICK)
        row=room_row(cid,lev,name,use,(x0,x1,low,end))
        if i<len(schedule):
            partition(lev,cid+"-separator",(x0,end),(x1,end))
        center=(low+end)*.5
        if use=="passage":
            room_access(row,(c,b.ENTRY_E_Y),(x,b.ENTRY_E_Y),(x+.62,b.ENTRY_E_Y))
        else:
            opening=b.aperture(center-low,1.10,b.Z[lev],2.14,"door")
            partition(lev,cid+"-corridor-wall",(x,low),(x,end),opening,row["id"],hinge=1 if west else -1)
            room_access(row,(c,center),(x-.062,center),(x+(-.68 if west else .68),center))
            furnishings(row,lev,(x0,x1,low,end),side,use)
        low=end+T


def fitout():
    for lev in range(3):
        key=b.level_group(lev)
        fit_main(lev,"south",SOUTH[lev])
        fit_main(lev,"north",NORTH[lev])
        fit_return(lev,"west",EAST_WEST[lev])
        # Footprint step separates the short waiting bay from the long eastern corridor.
        partition(lev,key+"-north-return-closure",(b.R-b.THICK,b.D-b.THICK),(b.XW-b.THICK,b.D-b.THICK))
        fit_return(lev,"east",EAST_EAST[lev])
        corridor=(b.XW+b.XE)/2
        z=b.Z[lev]
        b.route(key+"-main-corridor",key,[(.64,b.ROUTE_Y,z),(corridor,b.ROUTE_Y,z),(corridor,b.N-.71,z)])
        room_row(key+"-main-corridor",lev,"东西过道及北折通廊","passage",(.35,b.W-.35,b.YS,b.YN))
        # Local handwash and supply on the north-facing end, clear of the wing corridor.
        ui=next(r for r in b.ROOMS if r["id"]==key+"-main-corridor")
        b.blocks(key+"-corridor-landing-trim",[(b.XW+.02,b.XW+.083,b.N-1.33,b.N-.37,z+.07,z+.145)],
                 "interior_trim","trim",key,room=ui["id"])
