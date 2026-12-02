"""Six floor interiors and two independent meter-scale circulation cores."""
from __future__ import annotations
import math

from hdq_dimensions import (L1,LEVELS,ROOFS,STUDY,STAIRS,STAIR_HALF,STAIR_Y_START,STAIR_Y_FLIGHT_END,
                            STAIR_Y_LANDING_END,HALL,LIFT)
from hdq_shell import slab
from metric_geometry import Face,MeshBuffer,Port

GENERAL=('HDQ-04','HDQ-17','HDQ-19')
PUBLIC=('HDQ-09','HDQ-10','HDQ-18')


def register_rooms(builder):
    for lev,rows in STUDY['room_design'].items():
        for rid,name,extent,comment in rows:
            extent=list(extent)
            if rid=='L1-PRACTICE':
                extent[2]=8.62
            state='documented' if rid in ('101','103') else 'inferred'
            use='assembly' if rid=='101' else 'conference' if rid=='103' else 'circulation' if 'CIRC' in rid else 'research_display'
            builder.room(rid,lev,name,use,extent,state)
            builder.room_index[rid]['layout_is_display_inference']=True
            builder.room_index[rid]['use_source_ids']=list(PUBLIC if rid in ('101','103') else GENERAL)


def plates(builder, assets):
    for i,(lv,z) in enumerate(LEVELS.items()):
        m=MeshBuffer()
        slab(m,assets['floors']['L1'] if i==0 else assets['floors']['higher'],z-.219,z,'floor')
        builder.emit('PLATE-'+lv,'保存真实底板与竖井开口 '+lv,m,'floor',GENERAL,'inferred',lv,'support',group='楼板与吊顶')
        if lv!='L6':
            continue
        flags=MeshBuffer()
        for r in assets['floors']['A6_roof']:
            flags.prism(r,ROOFS['A6_plate']-.301,ROOFS['A6_plate']-.245,'plaster')
        builder.emit('UPPER-CEILING','六层浅吊顶面',flags,'ceiling',GENERAL,'inferred',lv,group='楼板与吊顶')


def beam_ceiling(builder):
    order=list(LEVELS)
    for i,lv in enumerate(order):
        z=LEVELS[lv]
        top=LEVELS[order[i+1]]-.233 if i+1<len(order) else ROOFS['A6_plate']-.266
        m=MeshBuffer()
        # Each wing has actual lamps, suspension rails and service face at human scale.
        for x in (-19.2,-16.0,-12.4,-8.2,-4.0,.2,4.4,8.6,12.77,15.35):
            for y in (2.49,6.91,11.25):
                if y<5.50 and (x<-15.0 or x>10.55 or -.55<x<1.885):continue
                m.box(x-.505,x+.504,y-.085,y+.085,top-.028,top+.001,'lining')
                m.box(x-.478,x+.471,y-.067,y+.067,top-.047,top-.030,'light')
                m.box(x-.552,x-.482,y-.088,y+.088,top-.039,top+.008,'frame')
                m.box(x+.482,x+.552,y-.088,y+.088,top-.039,top+.008,'frame')
        for x in (-13.2,-5.9,2.4,8.0):
            m.box(x-.055,x+.055,6.35,7.67,top-.110,top+.008,'plaster')
        builder.emit('CEILING-SERVICES-'+lv,'梁缝和实际灯具 '+lv,m,'equipment',GENERAL,'inferred',lv,group='内墙及公区')


def portal_component(builder,face,port,level,key):
    m=MeshBuffer()
    l,r=port.left,port.right
    h0,h1=port.bottom,port.head
    lip=.045
    for t in (l+.015,r-.017):
        face.band(m,t-lip*.52,t+lip*.56,h0+.004,h1+.060,-.023,.181,'post')
    face.band(m,l-.011,r+.012,h1-.048,h1+.059,-.024,.178,'post')
    hinge=face.p(l+.049,h0,.058)
    v=face.n; tangent=face.u
    def calc(x,y,z):return (hinge[0]+x*v[0]+y*tangent[0],hinge[1]+x*v[1]+y*tangent[1],z)
    d=min(.94,r-l-.104)
    m.box(.006,d,-.023,.020,h0+.023,h1-.044,'panelling',matrix=calc)
    for y in (h0+.19,h1-.316):
        m.box(.072,d-.032,-.036,-.020,y,y+.034,'lining',matrix=calc)
    m.tube([calc(d-.136,.042,h0+1.02),calc(d-.030,.042,h0+1.02)],.021,'iron',9)
    builder.emit(key,'实体门扇与实洞木框 '+key,m,'door',GENERAL,'inferred',level,'obstacle',group='内墙及公区')


def interior_partitions(builder):
    rules=[]
    for i,(lv,z) in enumerate(LEVELS.items()):
        upper=LEVELS[list(LEVELS)[i+1]]-.220 if i+1<len(LEVELS) else ROOFS['A6_plate']-.301
        wall_specs=[]
        active=[p for p in builder.records['rooms'] if p['level']==lv]
        north=[t for t in active if t['local_limits_xy_m'][1]>=8.10]
        south=[t for t in active if -1.7<t['local_limits_xy_m'][1]<-1.0]
        north=sorted(north,key=lambda t:t['local_limits_xy_m'][0])
        south=sorted(south,key=lambda t:t['local_limits_xy_m'][0])
        for j,t in enumerate(north[1:]):
            x=t['local_limits_xy_m'][0]-.092
            north_wall_end=14.24+.0197*(x+20.0)
            wall_specs.append(((x,8.14),(x,north_wall_end),[]))
        a=[]
        for item in north:
            rect=item['local_limits_xy_m']
            mid=(rect[0]+rect[2])*.5
            a.append((mid,1.44 if item['id']=='103' else 1.09))
        wall_specs.append(((-21.04,8.14),(17.32,8.14),a))
        for t in south[1:]:
            x=t['local_limits_xy_m'][0]-.09
            wall_specs.append(((x,-1.849),(x,5.53),[]))
        first=south[0]['local_limits_xy_m'][0]-.09
        last=south[-1]['local_limits_xy_m'][2]+.123
        doorpos=[]
        for j,item in enumerate(south):
            _,_,x,_=item['local_limits_xy_m']
            xp=(item['local_limits_xy_m'][0]+x)*.5
            if abs(xp)<2.2:xp-=1.27
            if lv=='L1' and j==len(south)-1:xp=4.98
            doorpos.append((xp,1.07))
        wall_specs.append(((first,5.59),(last,5.59),doorpos))
        wall_specs.append(((last,-1.74),(last,5.59),[]))
        # Flexible foyers retain a meaningful junction from the east entrance to the high wing.
        if lv=='L1':
            wall_specs.extend([
                ((5.468,-11.209),(10.41,-11.209),[(8.82,1.07)]),
                ((5.468,-15.423),(5.468,-11.211),[]),
                ((5.469,-1.516),(8.750,-1.516),[(6.42,1.02)]),
            ])
        for j,(a,b,doors) in enumerate(wall_specs):
            face=Face(a,b)
            axis=0 if abs(face.u[0])>.85 else 1
            ports=[]
            for k,(q,w) in enumerate(doors):
                mid=(q-a[axis])*face.u[axis]
                ap=Port(mid-w*.50,mid+w*.50,z,z+2.14)
                if ap.left<-.001 or ap.right>face.length+.001:
                    continue
                ports.append(ap)
                key=f'DOOR-{lv}-{j+1:02d}-{k+1:02d}'
                portal_component(builder,face,ap,lv,key)
                rules.append({'door':key,'center_local':face.p(mid,z,.062),'width_m':w})
            mesh=face.wall(z,upper,.144,ports)
            # Shallow baseboard strips align with the real partition openings.
            order=[(0,0),*[(p.left,p.right) for p in sorted(ports,key=lambda q:q.left)],(face.length,face.length)]
            for i,(lo,hi) in enumerate(zip(order,order[1:])):
                if hi[0]-lo[1]>.047:
                    face.band(mesh,lo[1],hi[0],z+.019,z+.100,-.016,.015,'lining')
                    face.band(mesh,lo[1],hi[0],z+.019,z+.100,.14,.165,'lining')
            builder.emit(f'PARTITION-{lv}-{j+1:02d}','内间墙、木踢脚与真实开口 '+lv,mesh,'wall',GENERAL,'inferred',lv,'obstacle',group='内墙及公区')
        # Closed lift doors, lintel rails, and return framing form a real shaft around floor voids.
        x0,y0,x1,y1=LIFT
        m=MeshBuffer()
        m.box(x0-.068,x0+.014,y0-.064,y1+.063,z,upper,'mortar')
        m.box(x1-.012,x1+.073,y0-.064,y1+.071,z,upper,'mortar')
        m.box(x0-.067,x1+.068,y0-.078,y0+.016,z,upper,'mortar')
        m.box(x0-.066,x1+.063,y1-.024,y1+.059,z,upper,'post')
        for x in (x0+.352,x1-.352):
            m.box(x-.027,x+.028,y1+.051,y1+.085,z+.003,z+2.081,'lining')
        m.box(x0+.327,x1-.327,y1+.049,y1+.076,z+2.031,z+2.098,'lining')
        m.box((x0+x1)/2-.016,(x0+x1)*.5+.015,y1+.070,y1+.096,z+.011,z+2.031,'frame')
        m.box(x1-.168,x1-.067,y1+.059,y1+.092,z+.897,z+1.208,'panelling')
        for k in range(2):
            m.box(x1-.139,x1-.091,y1+.091,y1+.108,z+.991+k*.065,z+1.026+k*.065,'light')
        builder.emit('LIFT-FACE-'+lv,'预览电梯井围护和闭合门面 '+lv,m,'equipment',GENERAL,'inferred',lv,'obstacle',group='内墙及公区')
    return rules


def stair(builder):
    order=list(LEVELS)
    records=[]
    for side,lanes in STAIRS.items():
        for j,(a,b) in enumerate(zip(order,order[1:])):
            low,high=LEVELS[a],LEVELS[b]
            n=10 if a=='L1' else 9
            dz=(high-low)/(2*n)
            mid=(low+high)*.5
            ys=STAIR_Y_START
            yl=STAIR_Y_FLIGHT_END
            reach=(ys-yl)/n
            mesh=MeshBuffer()
            railing=MeshBuffer()
            routes=[[(lanes[0],ys+.254,low)],[]]
            for k,x in enumerate(lanes):
                y=ys if k==0 else yl
                diff=-reach if k==0 else reach
                for i in range(n):
                    a0=y+diff*i
                    b0=a0+diff
                    lo,hi=sorted((a0,b0));za=low+(k*n+i+1)*dz
                    mesh.box(x-STAIR_HALF,x+STAIR_HALF,lo,hi,za-.274,za,'lining' if i%2 else 'stone_light')
                    mesh.box(x-STAIR_HALF+.012,x+STAIR_HALF-.012,a0-.024,a0+.026,za-.037,za,'panelling')
                    for s in (-1,1):
                        ymid=(lo+hi)*.5
                        xx=x+s*(STAIR_HALF-.048)
                        railing.tube([(xx,ymid,za+.017),(xx,ymid,za+.928)],.017,'iron',9)
                    routes[k].append((x,(lo+hi)*.5,za))
                for s in (-1,1):
                    xf=x+s*(STAIR_HALF-.048)
                    pts=[(xf,v,z+.936) for _,v,z in routes[k]]
                    if k==0:
                        pts.append((xf,yl-.153,mid+.934))
                    else:
                        pts.insert(0,(xf,yl-.157,mid+.934))
                        pts.append((xf,ys+.072,high+.934))
                    railing.tube(pts,.035,'frame',12)
            x0,x1=lanes[0]-STAIR_HALF,lanes[1]+STAIR_HALF
            mesh.box(x0,x1,STAIR_Y_LANDING_END+.023,yl+.018,mid-.26,mid,'stone_light')
            railing.tube([(x0+.036,STAIR_Y_LANDING_END+.049,mid+.923),(x1-.032,STAIR_Y_LANDING_END+.049,mid+.923)],.034,'frame',12)
            for i in range(17):
                xx=x0+.053+i*(x1-x0-.10)/16
                railing.tube([(xx,STAIR_Y_LANDING_END+.057,mid+.012),(xx,STAIR_Y_LANDING_END+.057,mid+.905)],.019,'iron',9)
            for s in (-1,1):
                x=x0+.037 if s<0 else x1-.035
                railing.tube([(x,STAIR_Y_LANDING_END+.055,mid+.923),(x,yl+.047,mid+.926)],.028,'frame',11)
            key=side+'-'+a
            rooms=a+'-CIRC' if a!='L1' else 'L1-CORRIDOR'
            builder.emit('FLIGHT-'+key,'两跑楼梯和真实转台 '+key,mesh,'stair',GENERAL,'inferred',a,'support',group='室内楼梯')
            builder.emit('STAIR-GUARD-'+key,'两跑梯栏、扶手和转台保护 '+key,railing,'rail',GENERAL,'inferred',a,'obstacle',rooms,group='室内楼梯')
            route=[*routes[0],(lanes[0],yl-.601,mid),(lanes[1],yl-.601,mid),*routes[1],(lanes[1],ys+.274,high)]
            builder.path('STAIR-'+key,a,route,width=.189)
            records.append({'side':side,'from':a,'to':b,'kind':'design_inferred_folded_stair','path_local_xyz':route,'riser_candidate_m':dz})
        # Edge guards for the final-level hole, preserving the shared north-side arrivals.
        m=MeshBuffer();z=LEVELS['L6']
        x0,x1=lanes[0]-STAIR_HALF,lanes[1]+STAIR_HALF
        for x in (x0-.016,x1+.018):
            m.tube([(x,STAIR_Y_LANDING_END-.008,z+.947),(x,STAIR_Y_START+.018,z+.947)],.035,'post',11)
            m.tube([(x,STAIR_Y_LANDING_END-.008,z+.208),(x,STAIR_Y_START+.018,z+.208)],.015,'frame',8)
            for i in range(20):
                yy=STAIR_Y_LANDING_END+.1+(STAIR_Y_START-STAIR_Y_LANDING_END-.15)*i/19
                m.tube([(x,yy,z),(x,yy,z+.927)],.016,'iron',9)
        m.tube([(x0,STAIR_Y_LANDING_END-.017,z+.946),(x1,STAIR_Y_LANDING_END-.017,z+.946)],.035,'post',11)
        builder.emit('UPPER-STAIR-GUARD-'+side,'六层楼梯井净空和护栏 '+side,m,'rail',GENERAL,'inferred','L6','obstacle','L6-CIRC',group='室内楼梯')
    return records


def placed(builder,rid,key,name,mesh,x,y,angle=0.,base=None,role='furniture',walk='obstacle',source=GENERAL,state='inferred'):
    room=builder.room_index[rid]
    lv=room['level']
    z=LEVELS[lv] if base is None else base
    c,s=math.cos(angle),math.sin(angle)
    result=MeshBuffer()
    result.merge(mesh,lambda a,b,d:(x+a*c-b*s,y+a*s+b*c,z+d))
    return builder.emit(key,name,result,role,source,state,lv,walk,rid,group=lv+' 陈设')


def desk(w=1.37,d=.67,ht=.747):
    m=MeshBuffer()
    m.cushion(0,0,ht-.054,ht,w,d,.034,'lining')
    for x in (-w*.428,w*.429):
        for y in (-d*.419,d*.418):
            m.tube([(x,y,.003),(x,y,ht-.048)],.023,'frame',10)
            m.cushion(x,y,.001,.023,.068,.075,.011,'stone_dark')
    m.box(-w*.432,w*.434,d*.382,d*.442,ht-.248,ht-.045,'panelling')
    m.box(-w*.392,w*.392,d*.401,d*.430,.261,.301,'ridge')
    return m


def chair(w=.443):
    m=MeshBuffer()
    for s in (-1,1):
        x=s*w*.36
        m.tube([(x*1.15,-.225,0),(x,-.203,.409),(x,.168,.448),(x*1.13,.203,0)],.019,'post',10)
        m.tube([(x,.169,.413),(x,.206,.815)],.016,'frame',9)
        m.tube([(x,-.188,.232),(x,.170,.262)],.014,'frame',8)
    m.cushion(0,-.02,.421,.470,w,.449,.047,'stone')
    m.cushion(0,.197,.592,.826,w-.032,.062,.036,'lining')
    return m


def cabinet(w=1.65,d=.45,h=1.78,boxes=False):
    m=MeshBuffer()
    for s in (-1,1):
        x=s*w*.487
        m.box(x-.021,x+.021,-d*.50,d*.51,.022,h,'panelling')
    m.box(-w*.477,w*.476,d*.418,d*.494,.022,h,'post')
    n=5
    for j in range(n):
        z=.068+j*(h-.072)/(n-1)
        m.box(-w*.488,w*.485,-d*.498,d*.471,z-.022,z+.020,'lining')
        if j==n-1:continue
        for i in range(8 if not boxes else 4):
            x=-w*.414+i*w*(.109 if not boxes else .216)
            wd=w*(.080 if not boxes else .178)
            height=.124+(.015*((j*4+i*11)%7))
            m.box(x,x+wd,-d*.411+i*.001,d*.239,z+.022,z+.026+height,
                  ('stone','stone_dark','panelling','alt')[(j+i)%4])
            m.box(x+.008,x+wd-.006,-d*.431+i*.001,-d*.410+i*.001,z+.061,z+.086,'lining')
    return m


def station(science=False):
    m=desk(1.43,.738,.758)
    h=.757
    if science:
        for x,y in ((-.326,.03),(.271,.13)):
            m.cushion(x,y,h,h+.042,.256,.237,.023,'post')
            m.tube([(x-.045,y+.066,h+.033),(x+.035,y+.108,h+.232),(x+.027,y+.080,h+.394)],.045,'frame',13)
            m.tube([(x+.019,y+.044,h+.285),(x+.091,y-.037,h+.432)],.046,'stone',16)
            m.tube([(x+.093,y-.038,h+.407),(x+.138,y-.075,h+.485)],.032,'frame',14)
            m.cushion(x+.02,y-.041,h+.114,h+.139,.216,.14,.013,'lining')
            m.tube([(x+.035,y+.042,h+.218),(x+.035,y+.037,h+.152)],.023,'iron',10)
            m.tube([(x-.075,y-.078,h+.105),(x-.021,y-.078,h+.105)],.020,'iron',10)
    else:
        m.cushion(.16,.166,h,h+.027,.359,.214,.011,'post')
        m.box(.121,.202,.150,.194,h+.023,h+.316,'frame')
        m.box(-.157,.475,.128,.173,h+.189,h+.566,'frame')
        m.box(-.141,.459,.117,.130,h+.209,h+.547,'glass_mid')
        m.cushion(0,-.17,h+.005,h+.026,.481,.141,.014,'post')
        for row in range(4):
            for col in range(12):
                x=-.21+col*.037
                y=-.223+row*.034
                m.box(x-.012,x+.012,y-.010,y+.010,h+.024,h+.032,'lining')
        m.cushion(.386,-.13,h+.004,h+.023,.070,.111,.024,'post')
    return m


def display_board():
    m=MeshBuffer()
    m.box(-.673,.673,-.026,.019,.590,1.762,'frame')
    m.box(-.649,.653,-.036,-.024,.618,1.734,'lining')
    for s in (-1,1):
        x=s*.578
        m.tube([(x,-.191,.024),(x,.205,.024)],.024,'post',10)
        m.tube([(x,.021,.024),(x,.021,.721)],.026,'post',10)
    for j in range(4):
        m.tube([(-.478+.073*n,-.043,.840+.171*j+math.sin(n*.54+j*.62)*.041) for n in range(14)],.007,'stone_dark',8)
    return m


def arrange_general(builder):
    for i,r in enumerate(builder.records['rooms']):
        rid=r['id']
        if rid in ('101','103') or r['use']=='circulation':
            continue
        x0,y0,x1,y1=r['local_limits_xy_m']
        mid=(x0+x1)*.5
        height=y1-y0
        width=x1-x0
        key=rid+'-'
        if rid=='L1-FOYER':
            placed(builder,rid,key+'FRONTDESK','东门厅接待台与资料匣',station(),7.29,-9.76,math.pi)
            placed(builder,rid,key+'BENCH-1','玻璃门候场座椅',chair(),8.57,-5.7,math.pi)
            placed(builder,rid,key+'BENCH-2','玻璃门候场座椅',chair(),7.76,-5.7,math.pi)
            placed(builder,rid,key+'INDICATOR','立式公共导向板',display_board(),6.20,-3.62,math.pi/2,role='equipment')
            continue
        if rid=='L1-CONTROL':
            placed(builder,rid,key+'AV-CAB-A','入墙远侧的储物及会务架',cabinet(1.38,.47,1.74,True),6.49,-14.68,math.pi)
            placed(builder,rid,key+'AV-CAB-B','折叠椅、线缆和桌上整理箱',cabinet(1.33,.46,1.74,True),9.38,-14.68,math.pi)
            placed(builder,rid,key+'DESK','控制工作台与外设',station(),6.38,-12.87,math.pi/2,role='equipment')
            placed(builder,rid,key+'SEAT','会务工作座',chair(),7.22,-12.85,-math.pi/2)
            continue
        storage=('设备','器材','周转','储','归档','工具','服务','准备')
        is_store=any(s in r['name'] for s in storage)
        is_study=any(t in r['name'] for t in ('光学','显微','观察','示教','演示','教学'))
        is_group=any(t in r['name'] for t in ('讨论','交流','会务','访客'))
        c=0
        for x in (x0+1.15,x1-1.19):
            c+=1
            placed(builder,rid,key+'CAB-'+str(c),'薄隔层书柜及分类容器',cabinet(1.46,.50,1.78,boxes=is_store),x,y1-.442,
                   role='equipment' if is_store else 'furniture')
        if is_group:
            m=desk(min(2.89,width-1.7),.844,.763)
            placed(builder,rid,key+'GROUP-TABLE','协作桌与实际脚架',m,mid,y0+height*.45)
            for q in range(3):
                xx=mid+(q-1)*min(.825,width*.13)
                for s in (-1,1):
                    placed(builder,rid,key+'CHAIR-'+str(q+1)+'-'+str(s+2),'协作座椅',chair(),xx,y0+height*.45+s*.798,
                           0 if s>0 else math.pi)
            placed(builder,rid,key+'BOARD','室内通用绘图面板',display_board(),x0+.52,y0+height*.53,math.pi/2,role='equipment')
        else:
            count=2 if width>4.6 else 1
            for j in range(count):
                x=mid+(j-(count-1)*.5)*min(2.44,width*.42)
                y=y0+height*.46
                placed(builder,rid,key+'DESK-'+str(j+1),'普通设备配置与实体案台' if is_study else '工作桌或辅助记录位',station(is_study),x,y,math.pi,role='equipment')
                placed(builder,rid,key+'CHAIR-'+str(j+1),'工位靠背椅',chair(),x,y+.802)
            if i%3==1 and width>5.4:
                placed(builder,rid,key+'BOARD','独立地面支承的课件架',display_board(),x0+.45,y0+1.42,math.pi/2,role='equipment')
