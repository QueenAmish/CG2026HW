
"""Five individually staged slabs, stairs, room envelopes and furnished teaching rooms."""
from __future__ import annotations
from math import cos, hypot, pi, sin
from xiong_mesh import CONTROLS, DATA, DOORS, LEVEL, Mesh, add_path, linepoint, poly_axis_mesh

L2_AISLE = 32.29
ROOMS={item['id']:item.copy() for item in DATA['rooms']}
for rid in ('L1-LOBBY','L2-WAIT','L2-205-BACK'):
    ROOMS[rid]['category'] = 'public_space'
ROOMS['L2-205']['door_center_architecture_u_s_m']=[L2_AISLE,23.6]
ROOMS['L1-E-SERVICE']['door_center_architecture_u_s_m']=[34.8,25.4]
ROOMS['L5-CAREER']['bounds_architecture_u_s_m']=[-.42,8.1,3.85,14.7]
ROOMS['L5-CAREER']['door_center_architecture_u_s_m']=[3.85,11.91]
ROOMS['L5-ARCHIVE']['bounds_architecture_u_s_m']=[-.42,15.16,3.85,21.78]
ROOMS['L5-ARCHIVE']['door_center_architecture_u_s_m']=[3.85,18.8]
ROOMS['L3-MEDIA']['bounds_architecture_u_s_m']=[1.9,25.9,15.83,33.55]
ROOMS['L3-P07']['door_center_architecture_u_s_m']=[17.0,27.06]
ROOMS['L3-P08']['door_center_architecture_u_s_m']=[17.0,30.65]
ROOMS['L2-205-BACK']['bounds_architecture_u_s_m']=[26.4,51.3,37.35,54.15]
ROOMS['L2-205-BACK']['door_center_architecture_u_s_m']=[35.81,51.3]

def floors():
    for lid,z in LEVEL.items():
        for i,poly in enumerate(DATA['slabs'][lid]):
            Mesh().prism(poly,z-.27,z,'floor').build(f'{lid} 实体层板和庭院边界',
                  f'{lid}.floor.{i:02d}',lid,'floor',('A-01','A-05','A-06','I-12'),'inferred',
                  'support',lid,anchor=i==0 and lid in ('L1','L3','L5'))
    court_leading=Mesh()
    for s0,s1 in ((7.10,13.44),(15.04,22.15)):
        for u in (5.92,):
            court_leading.rod((u,s0,15.67),(u,s1,15.67),.013,'joint',6)
    court_leading.build('中庭收缝','court.floor-joints','L1','moulding',('A-05','A-06'),'inferred',None,'L1')

def flight(comp, u, width, s0, s_end, lower, upper, begin_step, count, rise, level, heading):
    length=s_end-s0
    run=length/count
    b=Mesh()
    p=[]
    first=lower+begin_step*rise
    for i in range(count):
        v0,v1=(s0+run*i,s0+run*(i+1)) if heading==1 else (s_end-run*(i+1),s_end-run*i)
        top=first+(i+1)*rise
        b.block(u-width/2,v0,top-.22,u+width/2,v1,top,'concrete')
        b.block(u-width/2-.012,v0+.009,top-.026,u+width/2+.012,v1-.013,top,'sill')
        if i==0:
            bs=first-.29
        else:
            bs=first+i*rise-.24
        for ud in (-width*.39,width*.39):
            b.block(u+ud-.057,v0+.033,bs,u+ud+.057,v1-.028,top-.162,'steel')
        p.append((u,(v0+v1)/2,top))
    b.build('可编辑踏步、踢面与梯侧梁',comp,'Stairs','stair',('A-05','A-06','A-11','I-12'),'inferred',
            'support',level,anchor=comp=='S1.L1.first')
    rail=Mesh()
    for k,uu in enumerate((u-width*.47,u+width*.47)):
        begin=(uu,s0 if heading==1 else s_end,first+.96)
        end=(uu,s_end if heading==1 else s0,first+count*rise+.96)
        rail.rod(begin,end,.038,'steel',12)
        for j,e in enumerate(p):
            if j%3==0 or j==count-1:
                _,v,w=e
                along=(v-begin[1])/(end[1]-begin[1])
                rail.rod((uu,v,w),(uu,v,begin[2]+(end[2]-begin[2])*along),.021,'steel',10)
    rail.build('斜梯扶手与实支撑栏杆',comp+'.rail','Stairs','railing',('A-05','A-11'),'inferred','obstacle',level)
    return p

def stairs():
    lids=['L1','L2','L3','L4','L5']
    width=1.50; s0,s_end=8.67,12.51
    u1,u2=30.36,32.64
    for k,(lid,up) in enumerate(zip(lids,lids[1:])):
        z0,z1=LEVEL[lid],LEVEL[up]
        step=(z1-z0)/24
        f=flight(f'S1.{lid}.first',u1,width,s0,s_end,z0,z1,0,12,step,lid,1)
        back=flight(f'S1.{lid}.second',u2,width,s0,s_end,z0,z1,12,12,step,lid,-1)
        mid=z0+12*step
        Mesh().block(29.59,s_end,mid-.24,33.43,14.09,mid,'concrete').build(
            '主楼梯中间平台',f'S1.{lid}.landing','Stairs','stair',('A-05','A-11','I-12'),'inferred','support',lid)
        hand=Mesh().rod((29.61,14.02,mid+.98),(33.41,14.02,mid+.98),.042,'steel')
        for x in (29.61,30.56,31.51,32.46,33.41):
            hand.rod((x,14.02,mid),(x,14.02,mid+.98),.023,'steel')
        for x in (29.61,33.41):
            hand.rod((x,s_end,mid+.98),(x,14.02,mid+.98),.03,'steel')
        hand.build('楼梯中平台护栏',f'S1.{lid}.landing-rails','Stairs','railing',('A-05','A-11'),'inferred','obstacle',lid)
        bridge=Mesh()
        if k:
            for u in (29.43,33.62):
                bridge.rod((u,8.7,z0+.97),(u,14.24,z0+.97),.041,'steel')
                for s in (8.77,9.87,10.96,12.06,13.16,14.23):
                    bridge.rod((u,s,z0),(u,s,z0+.97),.026,'steel')
        bridge.build('各层楼梯洞安全边','S1.'+lid+'.well-guard','Stairs','railing',('A-05','I-12'),'inferred','obstacle',lid)
        add_path(f'S1_{lid}_to_{up}', up,[(u1,7.91,z0),*f,(u1,13.49,mid),(u2,13.49,mid),
                                            *back,(u2,7.91,z1)],.20)
    add_path('EastLobby_to_S1','L1',[(33.05,17.6,15.68),(34.2,16.3,15.68),(34.2,8.06,15.68),
                                   (32.64,7.91,15.68),(30.36,7.91,15.68)],.18)
    add_path('S1_L2_to_Hall205','L2',[(32.64,7.91,19.65),(34.12,7.97,19.65),(34.12,16.65,19.65),
                                   (33.33,21.94,19.65),(L2_AISLE,22.54,19.65),(L2_AISLE,23.96,19.65)],.19)
    for lid,u,s in [('L3',18.1,4.9),('L4',20.9,4.94),('L5',18.9,4.8)]:
        z=LEVEL[lid]
        add_path(f'{lid}_S1_to_primary_room',lid,[(32.64,7.91,z),(32.64,5.67,z),(u,5.67,z),(u,s-.36,z)],.19)
    for lid in ('L2','L3','L4'):
        z=LEVEL[lid]
        add_path(f'{lid}_S1_across_upper_landing',lid,[(32.64,7.91,z),(30.36,7.91,z)],.20)
    z0,z1=LEVEL['L1'],LEVEL['L2']
    rise=(z1-z0)/26
    flight('S2.L1.first',30.31,1.16,53.54,56.01,z0,z1,0,13,rise,'L1',1)
    flight('S2.L1.second',33.15,1.16,53.54,56.01,z0,z1,13,13,rise,'L1',-1)
    mid=z0+13*rise
    Mesh().block(29.62,56.01,mid-.23,33.82,56.90,mid,'concrete').build('后场辅助梯平台','S2.mid',
               'Stairs','stair',('A-11','I-03','I-15'),'inferred','support','L1')
    # Stair boundary is deliberately returned into the rear square rather than across the arc.
    guard=Mesh()
    guard.rod((29.39,53.57,z1+.95),(29.39,56.54,z1+.95),.037,'steel')
    guard.rod((34.03,53.57,z1+.95),(34.03,56.54,z1+.95),.037,'steel')
    for u in (29.39,34.03):
        for s in (53.65,54.59,55.56,56.50):
            guard.rod((u,s,z1),(u,s,z1+.95),.025,'steel')
    guard.build('后场楼梯上口栏杆','S2.toprails','Stairs','railing',('A-11','I-15'),'inferred','obstacle','L2')

def door_rule(row):
    nid=row['id']
    u0,s0,u1,s1=row['bounds_architecture_u_s_m']
    du,ds=row['door_center_architecture_u_s_m']
    side=min(range(4),key=lambda j:[abs(ds-s0),abs(du-u1),abs(ds-s1),abs(du-u0)][j])
    normal= [(0,1),(-1,0),(0,-1),(1,0)][side]
    span= [((u0,s0),(u1,s0)),((u1,s0),(u1,s1)),((u1,s1),(u0,s1)),((u0,s1),(u0,s0))][side]
    width= {'L1-101':1.5,'L1-105':1.88,'L2-205':1.83,'L2-203':1.28,'L3-313':1.20,
            'L4-411':1.12,'L2-205-BACK':1.17,'L2-WAIT':1.45}.get(nid,.94)
    return side,normal,span,width

def room_shells():
    for rid,row in ROOMS.items():
        if rid in ('L1-LOBBY','L2-WAIT'):
            continue
        z=LEVEL[row['level']]
        lid=row['level']
        u0,s0,u1,s1=row['bounds_architecture_u_s_m']
        door,normal,axis,w=door_rule(row)
        center=tuple(row['door_center_architecture_u_s_m'])
        nx,ny=normal
        zz=LEVEL.get('L'+str(int(lid[1])+1),z+3.3)-.27
        if rid=='L2-205':
            zz=26.61
        src=row['source_ids'] or ['A-01']
        wall=Mesh(); leaves=Mesh(); hardware=Mesh()
        for i,(a,b) in enumerate(fig_sides(u0,s0,u1,s1)):
            x0,y0=a; x1,y1=b
            length=hypot(x1-x0,y1-y0)
            if i!=door:
                if i==3 and rid in ('L5-CAREER','L5-ARCHIVE'):
                    continue
                if i==0 and s0<.90 and u1>3.80 and rid not in ('L3-P06',):
                    continue
                if rid.startswith('L2-P') and i==3:
                    continue
                if rid in ('L3-R04','L3-R05','L3-R06') and i==3:
                    continue
                has_scene_window=rid in ('L1-105','L2-203','L4-411') and i in (1,2)
                if has_scene_window and length>3.6:
                    lg=.42 if rid=='L1-105' else .70
                    a0,b0=length*.21,length*.73
                    bottom=z+1.56 if rid=='L1-105' else z+.92
                    top=z+2.46 if rid=='L1-105' else z+2.55
                    left,right=linepoint(a,b,a0),linepoint(a,b,b0)
                    wall.panel(a,left,z,zz,.15,'wall_i')
                    wall.panel(right,b,z,zz,.15,'wall_i')
                    wall.panel(left,right,z,bottom,.15,'wall_i')
                    wall.panel(left,right,top,zz,.15,'wall_i')
                    hardware.panel(left,right,bottom,bottom+.048,.18,'sill')
                    hardware.panel(left,right,top-.047,top,.13,'steel')
                    hardware.panel(left,right,bottom+.05,top-.052,.022,'glass')
                    for j in range(1,round((b0-a0)/lg)):
                        p=linepoint(a,b,a0+(b0-a0)*j/max(1,round((b0-a0)/lg)))
                        hardware.rod((*p,bottom+.05),(*p,top-.05),.022,'steel',6)
                elif rid=='L2-205' and i==2:
                    # Two dressing doors flank the acoustically solid center.
                    width=1.22
                    p0,p1,p2,p3=[linepoint(a,b,x) for x in (2.65,2.65+width,length-2.52,length-1.30)]
                    for aa,bb in [(a,p0),(p1,p2),(p3,b)]:
                        wall.panel(aa,bb,z,zz,.21,'acoustic')
                    for aa,bb in [(p0,p1),(p2,p3)]:
                        wall.panel(aa,bb,z+2.65,zz,.21,'acoustic')
                elif rid=='L2-205-BACK' and i==2:
                    wall.panel(a,(34.17,a[1]),z,zz,.17,'wall_i')
                    wall.panel((29.20,b[1]),b,z,zz,.17,'wall_i')
                    wall.panel((34.17,a[1]),(29.20,b[1]),z+2.5,zz,.17,'wall_i')
                elif rid=='L2-205' and i==1:
                    starts=[8.5,14.7,19.5]
                    prev=a
                    for y in starts:
                        p0,p1=linepoint(a,b,y),linepoint(a,b,y+1.56)
                        wall.panel(prev,p0,z,zz,.20,'acoustic')
                        wall.panel(p0,p1,z+2.72,zz,.21,'acoustic')
                        prev=p1
                    wall.panel(prev,b,z,zz,.20,'acoustic')
                else:
                    wall.panel(a,b,z,zz,.17 if rid!='L2-205' else .21,'acoustic' if rid=='L2-205' else 'wall_i')
                continue
            ux,uy=(x1-x0)/length,(y1-y0)/length
            left=(center[0]-ux*w/2,center[1]-uy*w/2)
            right=(center[0]+ux*w/2,center[1]+uy*w/2)
            high=z+(2.98 if rid=='L2-205-BACK' else 2.57 if rid=='L2-205' else 2.15 if w<1.24 else 2.35)
            if rid=='L2-205':
                left_glazing=(20.73,s0)
                right_glazing=(29.72,s0)
                wall.panel(a,left_glazing,z,zz,.17,'acoustic')
                wall.panel(right_glazing,left,z,zz,.17,'acoustic')
                wall.panel(left_glazing,right_glazing,z,z+2.12,.17,'acoustic')
                wall.panel(left_glazing,right_glazing,z+3.08,zz,.17,'acoustic')
            else:
                wall.panel(a,left,z,zz,.17,'wall_i')
            wall.panel(right,b,z,zz,.17,'wall_i')
            wall.panel(left,right,high,zz,.17,'wall_i')
            hardware.panel(left,right,high-.067,high+.073,.235,'wood_dark')
            for p,q in ((left,-1),(right,1)):
                hardware.panel(p,(p[0]+ux*q*.075,p[1]+uy*q*.075),z,high,.220,'wood_dark')
            leaves_n=2 if w>1.35 else 1
            hinges=[(left,1)] if leaves_n==1 else [(left,1),(right,-1)]
            for hinge,index in hinges:
                leaf0=(hinge[0]+nx*.11,hinge[1]+ny*.11)
                leaf1=(hinge[0]+nx*(w/leaves_n-.055),hinge[1]+ny*(w/leaves_n-.055))
                leaves.panel(leaf0,leaf1,z+.023,high-.068,.052,'wood')
                handle=(leaf1[0]-nx*.14,leaf1[1]-ny*.14)
                leaves.rod((handle[0],handle[1],z+.95),(handle[0]+ux*index*.095,handle[1]+uy*index*.095,z+.95),.018,'steel',10)
            av=(center[0]-nx*.32,center[1]-ny*.32,z)
            bv=(center[0]+nx*.37,center[1]+ny*.37,z)
            DOORS.append({'room_id':rid,'level':lid,'normal_in':normal,'center_u_s_m':center,'station_out':av,'station_in':bv,
                          'fixture_door_width_m':w})
            # Backstage has a separate bridge landing and a stage-side tread check.
            if rid!='L2-205-BACK':
                add_path('room_door_'+rid,lid,[av,(center[0],center[1],z),bv],.19)
        cat='Hall 205' if rid=='L2-205' else 'Lecture 105' if rid=='L1-105' else lid
        wall.build(row['name']+'实墙与开口',rid+'.partition',cat,'wall',src,'inferred','obstacle',lid,rid)
        hardware.build(row['name']+'门套及可编辑框扇',rid+'.frames',cat,'window',src,'inferred','obstacle',lid,rid)
        leaves.build(row['name']+'开启门扇',rid+'.door-leaf',cat,'door',src,'inferred','obstacle',lid,rid)
        marker=Mesh()
        uu,ss=center[0]-nx*.102,center[1]-ny*.102
        if nx:
            marker.block(uu-.012,ss+w/2+.12,z+1.69,uu+.012,ss+w/2+.41,z+1.84,'screen')
        else:
            marker.block(uu+w/2+.12,ss-.012,z+1.69,uu+w/2+.41,ss+.012,z+1.84,'screen')
        marker.build(row['name']+'房间标牌底板',rid+'.plaque',cat,'sign',src,'inferred',None,lid,rid)

def fig_sides(u0,s0,u1,s1):
    return [((u0,s0),(u1,s0)),((u1,s0),(u1,s1)),((u1,s1),(u0,s1)),((u0,s1),(u0,s0))]

def oriented(u,s,x,y,yaw):
    return (u+x*cos(yaw)-y*sin(yaw),s+x*sin(yaw)+y*cos(yaw))

def soft_chair(m,u,s,z,yaw=0.,variant='studio'):
    w=.445 if variant=='studio' else .46
    bottom=[oriented(u,s,x,y,yaw) for x,y in [(-w*.45,-.196),(w*.45,-.196),(w*.50,.191),(-w*.50,.191)]]
    m.wedge(bottom,z+.415,z+.479,'seat')
    for i,(x,y) in enumerate([(-.171,-.158),(.171,-.158),(-.183,.139),(.183,.139)]):
        a,b=oriented(u,s,x,y,yaw); c,d=oriented(u,s,x*1.16,y*1.13,yaw)
        m.rod((c,d,z+.004),(a,b,z+.43),.017,'steel',8)
    a,b=oriented(u,s,-.18,-.15,yaw); c,d=oriented(u,s,.18,-.15,yaw)
    m.rod((a,b,z+.424),(a,b-.020*cos(yaw),z+.832),.018,'steel',8)
    m.rod((c,d,z+.424),(c,d-.020*cos(yaw),z+.832),.018,'steel',8)
    a=oriented(u,s,-.209,-.173,yaw); b=oriented(u,s,.209,-.173,yaw)
    m.panel(a,b,z+.63,z+.866,.052,'seat')
    return m

def table(m,u,s,z,x,y,h=.74,material='wood'):
    m.block(u-x/2,s-y/2,z+h-.05,u+x/2,s+y/2,z+h,material)
    for du,ds in [(-x*.427,-y*.36),(x*.427,-y*.36),(-x*.427,y*.36),(x*.427,y*.36)]:
        m.block(u+du-.031,s+ds-.032,z+.006,u+du+.031,s+ds+.032,z+h-.045,'steel')
    return m

def cabinet(m,u,s,z,w,d,h):
    m.block(u-w/2,s-d/2,z+.055,u+w/2,s+d/2,z+h,'wood')
    faces=max(1,round(w/.41))
    for i in range(faces):
        xx=u-w/2+(i+.5)*w/faces
        m.block(xx-w/faces*.455,s-.5*d-.032,z+.16,xx+w/faces*.455,s-.5*d,z+h-.08,'wood_dark')
        m.rod((xx+w/faces*.24,s-d*.5-.061,z+h*.63),(xx+w/faces*.24,s-d*.5-.061,z+h*.63+.095),.012,'steel',8)
    m.block(u-w/2-.01,s-d/2-.01,z+h,u+w/2+.01,s+d/2+.01,z+h+.044,'coping')
    return m

def display_screen(m,u,s,z,w,h,face='s',floor=None):
    if face=='s':
        m.block(u-w/2-.05,s-.075,z-.05,u+w/2+.05,s+.035,z+h+.05,'shadow')
        m.block(u-w/2,s-.087,z,u+w/2,s-.074,z+h,'screen')
        if floor is not None:
            for x in (u-w*.24,u+w*.24):
                m.block(x-.035,s-.015,floor,x+.035,s+.040,z+.05,'steel')
    elif face=='e':
        m.block(u-.053,s-w/2-.05,z-.05,u+.056,s+w/2+.05,z+h+.05,'shadow')
        m.block(u+.057,s-w/2,z,u+.07,s+w/2,z+h,'screen')
        if floor is not None:
            for y in (s-w*.24,s+w*.24):
                m.block(u-.036,y-.034,floor,u+.025,y+.034,z+.05,'steel')
    return m

def upright(m,u,s,z,digital=False):
    width=1.44; deep=.57 if not digital else .37
    m.block(u-width/2,s-deep/2,z+.17 if not digital else z+.65,u+width/2,s+deep/2,z+1.18 if not digital else z+.82,'shadow')
    m.block(u-width/2+.045,s+.18,z+.665,u+width/2-.045,s+.43,z+.739,'wood_dark')
    for j in range(44):
        x=u-.65+j*.0302
        m.block(x,s+.231,z+.74,x+.027,s+.428,z+.759,'white_keys')
        if j%7 in (0,1,3,4,5):
            m.block(x+.021,s+.238,z+.757,x+.037,s+.347,z+.778,'black_keys')
    for x in (u-width*.43,u+width*.43):
        m.block(x-.035,s-.11,z+.011,x+.035,s+.173,z+.684,'shadow')
    table(m,u,s+.78,z,.625,.35,.49,'seat')
    return m

def fixture(row,kind,mesh,role='furniture',evidence=None,**extra):
    rid=row['id']; lid=row['level']
    cat='Hall 205' if rid=='L2-205' else 'Lecture 105' if rid=='L1-105' else lid
    p=row['source_ids'] or ['A-01']
    return mesh.build(row['name']+' '+kind,rid+'.'+kind,cat,role,p,evidence or 'inferred','obstacle',lid,rid,**extra)

def general_furnishing():
    for rid,row in ROOMS.items():
        if rid in ('L1-105','L2-205'):
            continue
        u0,s0,u1,s1=row['bounds_architecture_u_s_m']; u=(u0+u1)/2; s=(s0+s1)/2; z=LEVEL[row['level']]
        width,depth=u1-u0,s1-s0
        if rid=='L1-LOBBY':
            desk=cabinet(Mesh(),34.33,19.90,z,1.56,.57,.91)
            table(desk,34.33,20.23,z,1.5,.66,.75)
            soft_chair(desk,34.38,20.80,z,pi)
            fixture(row,'reception-desk',desk)
            bench=Mesh()
            for s1a in (15.23,16.12):
                table(bench,34.42,s1a,z,1.36,.38,.46,'seat')
            fixture(row,'lobby-benches',bench)
        elif rid=='L1-101':
            audience=Mesh()
            for bi in range(4):
                du=u0+2.12+bi*3.60
                for k in range(10):
                    ang=2*pi*k/10.0
                    soft_chair(audience,du+1.22*cos(ang),s+1.53*sin(ang)-.03,z,ang-pi/2)
                for k in range(5):
                    soft_chair(audience,du+(k-2)*.55,s+2.83,z,pi)
            fixture(row,'loose-activity-chairs',audience,evidence='photo_estimated',seat_count=60)
            platform=Mesh().block(u0+.8,s1-1.24,z,u1-.58,s1-.22,z+.245,'wood')
            display_screen(platform,u,s1-.14,z+.64,5.52,1.85,'s')
            fixture(row,'small-activity-stage',platform,'equipment','photo_estimated')
            rack=cabinet(Mesh(),u0+.92,s0+.65,z,1.11,.4,.84)
            fixture(row,'mobile-rack',rack)
            light=Mesh()
            for ss in (s0+1.42,s1-1.28):
                light.rod((u0+.45,ss,z+3.38),(u1-.39,ss,z+3.38),.033,'steel')
                for xx in range(12):
                    ux=u0+.74+xx*1.15
                    light.rod((ux,ss,z+3.38),(ux,ss+.07,z+3.26),.051,'screen',10)
            fixture(row,'track-lights',light,'equipment','photo_estimated')
            go=Mesh()
            for ss in (s-2.35,s+2.22):
                go.block(u0+.04,ss-.047,z+.001,u1-.045,ss+.047,z+.006,'band')
            for xx in (u0+1.25,u1-1.29):
                go.block(xx-.04,s0+.055,z+.001,xx+.04,s1-.043,z+.006,'band')
            go.build('101 室内实铺地面色带','L1-101.inlay','L1','moulding',('I-05','I-16'),'photo_estimated',None,'L1')
        elif rid=='L2-203':
            study=Mesh()
            for j,ss in enumerate((s0+2.15,s0+5.71)):
                for i in range(5):
                    ux=u0+2.13+2.60*i
                    table(study,ux,ss,z,1.92,.76)
                    for k in range(3):
                        soft_chair(study,ux+.53*(k-1),ss-.64,z)
                        soft_chair(study,ux+.53*(k-1),ss+.64,z,pi)
            fixture(row,'art-tables-and-sixty-seats',study,seat_count=60)
            tools=Mesh()
            for k in range(5):
                xx=u0+1.48+2.71*k; yy=s1-.92
                for q in (-.29,.29):
                    tools.rod((xx+q,yy+.22,z),(xx+q*.61,yy-.08,z+1.59),.036,'wood')
                tools.rod((xx,yy-.51,z),(xx,yy-.03,z+1.44),.034,'wood')
                tools.block(xx-.35,yy-.13,z+.81,xx+.34,yy-.018,z+.872,'wood_dark')
                tools.panel((xx-.265,yy-.096),(xx+.265,yy-.096),z+.88,z+1.36,.045,'plaster')
            fixture(row,'five-easels',tools)
            unit=display_screen(Mesh(),u1-.34,s+.99,z+1.12,1.95,1.13,'e',z)
            for k in range(2):
                ux=u0+.83+k*1.2
                cabinet(unit,ux,s1-.32,z,.96,.52,.81)
                unit.block(ux-.44,s1-.53,z+.86,ux+.44,s1-.15,z+.916,'sill')
                unit.rod((ux+.13,s1-.37,z+.915),(ux+.13,s1-.37,z+1.125),.016,'steel')
            fixture(row,'display-and-wash-counter',unit,'equipment','documented')
        elif rid=='L3-313':
            walls=Mesh()
            for ax,bx in [(u0+.38,u0+10.35),(u0+12.8,u1-.45)]:
                zz=z+.30
                walls.panel((ax,s1-.105),(bx,s1-.105),zz,z+2.32,.044,'glass')
                walls.rod((ax,s1-.38,z+1.01),(bx,s1-.38,z+1.01),.029,'wood')
                walls.rod((ax,s1-.38,z+.768),(bx,s1-.38,z+.768),.025,'wood')
                for i in range(1,round((bx-ax)/1.38)+1):
                    ux=ax+(bx-ax)*i/(round((bx-ax)/1.38)+1)
                    walls.rod((ux,s1-.38,z),(ux,s1-.38,z+1.03),.021,'steel')
                    walls.rod((ux,s1-.14,zz),(ux,s1-.14,z+2.32),.011,'steel')
            fixture(row,'mirror-and-ballet-barres',walls,'equipment')
            st=cabinet(Mesh(),u0+1.8,s0+.34,z,2.03,.49,.69)
            table(st,u1-1.22,s0+.39,z,1.25,.37,.46,'seat')
            st.block(u1-.54,s1-.48,z,u1-.21,s1-.2,z+.83,'screen')
            fixture(row,'shoe-cubbies-and-audio',st)
        elif rid=='L4-411':
            furn=Mesh()
            for k in range(4):
                table(furn,u-3.45+k*2.37,s,z,2.34,1.61,.75,'wood_dark')
            for j in range(12):
                ux=u-4.52+j*.81
                soft_chair(furn,ux,s-1.27,z,0)
                soft_chair(furn,ux,s+1.27,z,pi)
                for yy,sign in ((s-.56,1),(s+.56,-1)):
                    furn.block(ux-.077,yy-.055,z+.75,ux+.077,yy+.053,z+.783,'shadow')
                    furn.rod((ux,yy,z+.78),(ux,yy+.16*sign,z+.99),.012,'steel',8)
            fixture(row,'conference-table-chairs-and-mics',furn,evidence='photo_estimated')
            av=display_screen(Mesh(),u1-.25,s,z+1.11,2.16,1.23,'e',z)
            av.rod((u1-.166,s,z+2.61),(u1-.12,s,z+2.61),.158,'light',32)
            av.block(u1-.62,s1-.79,z,u1-.25,s1-.3,z+1.93,'plaster')
            for j in range(6):
                av.block(u1-.246,s1-.78,z+1.44+j*.073,u1-.232,s1-.33,z+1.467+j*.073,'shadow')
            fixture(row,'screen-clock-and-conditioning',av,'equipment','photo_estimated')
            curtain=Mesh()
            for i in range(52):
                ux=u0+.47+i*.273
                yy=s0+.21+(.11 if i%2 else .028)
                curtain.panel((ux,yy),(ux+.19,s0+.16),z+.14,z+2.56,.039,'acoustic')
            fixture(row,'curtains',curtain,'equipment','photo_estimated')
        elif rid.startswith(('L2-P','L3-P')) or rid[:4] in ('L2-R','L3-R'):
            zrow=u1-.83; s_row=s0+.8
            inst=upright(Mesh(),zrow,s_row,z,digital=rid[3]=='P')
            fixture(row,'instrument-and-bench',inst,'equipment','documented' if rid[3]=='P' else 'inferred')
            m=cabinet(Mesh(),u0+.59,s1-.385,z,.62,.35,1.31)
            for i in range(5):
                xx=u0+.32+i*(width-.65)/5.
                m.panel((xx,s0+.13),(xx+.23,s0+.13),z+.79,z+2.13,.083,'acoustic')
            fixture(row,'cabinet-and-acoustic-panels',m)
        elif rid in ('L3-MEDIA','L4-PC','L5-MEDIA'):
            teaching=Mesh()
            count=0
            for j in range(5):
                xx=u0+1.30+j*(width-3.0)/4
                for k in range(3 if rid=='L5-MEDIA' else 5):
                    yy=s0+.74+k*(depth-1.82)/(2 if rid=='L5-MEDIA' else 4)
                    table(teaching,xx,yy,z,1.13,.46,.73)
                    soft_chair(teaching,xx,yy+.45,z,pi)
                    if rid=='L4-PC':
                        for dx in (-.21,.21):
                            teaching.block(xx+dx-.15,yy-.16,z+.81,xx+dx+.15,yy-.091,z+1.02,'screen')
                            teaching.block(xx+dx-.035,yy-.139,z+.735,xx+dx+.036,yy-.104,z+.822,'steel')
                            count+=1
            fixture(row,'classroom-tables-and-terminals',teaching,device_count=count)
            m=display_screen(Mesh(),u1-.25,s0+1.21,z+1.05,1.55,.89,'e',z)
            cabinet(m,u1-.91,s1-.47,z,.83,.39,1.03)
            fixture(row,'media-and-teacher-console',m,'equipment')
        elif rid=='L1-E-SERVICE':
            m=Mesh()
            for j in range(3):
                xx=u0+.69+j*1.19; yy=s1-.74
                m.block(xx-.22,yy-.32,z,xx+.22,yy+.31,z+.41,'coping')
                m.rod((xx,yy,z+.39),(xx,yy,z+.45),.218,'plaster',20)
                m.block(xx-.23,yy+.17,z+.39,xx+.23,yy+.31,z+.74,'plaster')
                m.block(xx+.34,yy-.54,z+.12,xx+.375,yy+.37,z+1.99,'wood')
            cabinet(m,u0+1.32,s0+.49,z,2.05,.51,.83)
            fixture(row,'cubicles-and-wash-counter',m,'fixture')
        elif rid=='L2-WAIT':
            m=Mesh()
            for k in range(3):
                table(m,u0+1.6,s0+1.25+k*1.57,z,1.15,.40,.45,'seat')
            cabinet(m,u1-.95,s1-.74,z,1.48,.57,.92)
            fixture(row,'waiting-benches-and-ticket-counter',m)
        elif rid=='L2-205-BACK':
            case=Mesh()
            cabinet(case,u0+1.30,s1-.43,z,1.99,.48,1.64)
            cabinet(case,u1-.78,s1-.33,z,1.32,.47,.96)
            for j in range(2):
                xx=u0+.89+j*2.13
                case.block(xx-.37,s0+.2,z+.115,xx+.37,s0+.93,z+.55,'shadow')
                for p in (-.29,.28):
                    case.rod((xx+p,s0+.25,z+.065),(xx+p,s0+.87,z+.065),.061,'rubber',10)
            fixture(row,'instrument-cases-and-store',case)
        else:
            if rid=='L1-N-SUPPORT':
                n=4
            elif rid in ('L3-308','L4-E-WORK'):
                n=3
            else:
                n=2
            m=Mesh()
            for j in range(n):
                xx=u0+1.2+(width-2.4)*j/max(1,n-1)
                yy=s0+depth*.34
                table(m,xx,yy,z,min(width/(n+.45),1.30),.63)
                soft_chair(m,xx,yy+.64,z,pi)
            cabinet(m,u1-.75,s1-.33,z,1.04,.56,1.24)
            fixture(row,'desks-chairs-and-cabinets',m)
