
"""301 outer wall openings, lake terrace, entry portico and roof."""
from __future__ import annotations

from math import cos, hypot, pi, sin
from xiong_mesh import (
    CAMPUS, DATA, EXTERIOR, LEVEL, PLAN, ROOF, Mesh, add_contact, add_path,
    grade_top, linepoint, local, text_mesh,
)

ARROW = ((40.121,4.786),(41.633,47.918))

def road_east(s):
    a,b=ARROW
    return a[0]+(b[0]-a[0])*(s-a[1])/(b[1]-a[1])

def shell_openings(tag,a,b,bottom,top,holes,material='tile',where='Outer walls',lv=None,refs=EXTERIOR,state='inferred',thick=.30):
    ln=hypot(b[0]-a[0],b[1]-a[1])
    if ln<.04:
        return
    holes=sorted(holes)
    cursor=0.
    structure=Mesh()
    hardware=Mesh()
    def span(obj,p,q,z0,z1,thickness,color,offset=0.):
        if q-p>.006:
            obj.panel(linepoint(a,b,p),linepoint(a,b,q),z0,z1,thickness,color,offset)
    for left,right,z0,z1,kind in holes:
        left=max(cursor,left)
        right=min(ln,right)
        if right-left<.18:
            continue
        span(structure,cursor,left,bottom,top,thick,material)
        span(structure,left,right,bottom,z0,thick,material)
        span(structure,left,right,z1,top,thick,material)
        if kind not in ('air','door'):
            frame=.064 if kind=='wide' else .051
            span(hardware,left-.06,right+.06,z0-.065,z0+.035,.34,'sill')
            span(hardware,left,right,z0,z0+frame,.12,'steel')
            span(hardware,left,right,z1-frame,z1,.12,'steel')
            span(hardware,left,left+frame,z0+frame,z1-frame,.12,'steel')
            span(hardware,right-frame,right,z0+frame,z1-frame,.12,'steel')
            span(hardware,left+frame,right-frame,z0+frame,z1-frame,.028,'glass')
            n=max(2,round((right-left)/.78))
            for k in range(1,n):
                x=left+(right-left)*k/n
                span(hardware,x-.022,x+.022,z0+frame,z1-frame,.13,'steel')
            if z1-z0>1.27:
                zz=z0+(z1-z0)*.60
                span(hardware,left+frame,right-frame,zz-.024,zz+.024,.14,'steel')
        elif kind=='air':
            span(hardware,left,right,z0-.06,z0+.055,.32,'coping')
        cursor=right
    span(structure,cursor,ln,bottom,top,thick,material)
    structure.build(tag+' 墙体与开洞',tag+'.wall',where,'wall',refs,state,'obstacle',lv,
                   opening_count=len(holes))
    hardware.build(tag+' 窗台框扇',tag+'.frames',where,'window',refs,state,'obstacle',lv)

def bays(a,b,n,z0,z1,kind='window',ratio=.65,inset=.34):
    length=hypot(b[0]-a[0],b[1]-a[1])
    if not n or length<1.45:
        return []
    mod=(length-2*inset)/n
    return [(inset+(i+(1-ratio)/2)*mod,inset+(i+(1+ratio)/2)*mod,z0,z1,kind) for i in range(n)]

def trim_poly(mesh,ring,z0,z1,width,mat,omit=None):
    for a,b in zip(ring,ring[1:]):
        if omit and omit(a,b):
            continue
        mesh.panel(a,b,z0,z1,width,mat)
    return mesh

def south_round(lid,z,ceiling):
    points=DATA['south_arc']
    circle_center=(30.2,49.48)
    wall=Mesh()
    frame=Mesh()
    for i,(p,q) in enumerate(zip(points,points[1:])):
        if i%4==0 or i%4==3:
            high=True
        else:
            high=False
        # Continuous round apron outside a recessed arc of actual glazed openings.
        if lid=='L1':
            off=.57
            sill,head=z+.53,z+2.64
        elif lid=='L2':
            off=.41
            sill,head=z+.77,z+2.81
        else:
            off=.10
            sill,head=z+1.14,z+2.44
        def inward(x):
            dx,dy=circle_center[0]-x[0],circle_center[1]-x[1]
            h=hypot(dx,dy)
            return (x[0]+dx/h*off,x[1]+dy/h*off)
        a,b=inward(p),inward(q)
        if high or lid=='L3':
            wall.panel(a,b,z,ceiling,.29,'tile')
        else:
            wall.panel(a,b,z,sill,.28,'tile')
            wall.panel(a,b,head,ceiling,.28,'tile')
            frame.panel(a,b,sill+.034,head-.044,.031,'glass')
            frame.panel(a,b,sill-.025,sill+.054,.235,'sill')
            frame.panel(a,b,head-.048,head+.01,.108,'steel')
            frame.panel(a,b,sill+(head-sill)*.57,sill+(head-sill)*.57+.037,.091,'steel')
    wall.build('南端弧面窗洞和弧壁',f'{lid}.south.curved-wall','Outer walls','wall',ROOF,'inferred','obstacle',lid)
    frame.build('南端弧面分格窗',f'{lid}.south.curved-window','Outer walls','window',ROOF,'inferred','obstacle',lid)
    for tag,zz,h,t,mat in [('belt',z+.057,.129,.47,'coping'),('drip',ceiling-.22,.11,.37,'sill')]:
        trim_poly(Mesh(),points,zz,zz+h,t,mat).build('曲廊实体沿板',f'{lid}.south.{tag}','Outer walls','moulding',ROOF,'photo_estimated',None,lid)

def primary_exterior():
    p=DATA['outer_frozen_nodes']
    for lid,top in [('L1',19.37),('L2',23.08),('L3',28.61)]:
        z=LEVEL[lid]
        south_round(lid,z,top)
        for i in range(9,23):
            a,b=p[i],p[i+1]
            ln=hypot(b[0]-a[0],b[1]-a[1])
            if i==20:
                pieces=[(4.786,8.23,'north-return'),(27.19,47.918,'road-wing')]
                if lid=='L3':
                    pieces=[(4.786,8.23,'north-return'),(8.23,27.19,'high-gallery'),(27.19,47.918,'road-wing')]
                for s0,s1,name in pieces:
                    back=1.28 if name=='high-gallery' else 0
                    ep0,ep1=(road_east(s0)-back,s0),(road_east(s1)-back,s1)
                    number=6 if name=='road-wing' else (4 if name=='high-gallery' else 1)
                    nwin=(z+.64,z+2.66) if lid=='L1' else (z+1.01,z+2.34)
                    holes=bays(ep0,ep1,number,*nwin,'wide' if lid=='L1' else 'window',.73 if lid=='L1' else .74)
                    shell_openings(f'{lid}.east.{name}',ep0,ep1,z,top,holes,lv=lid)
                    if name=='road-wing':
                        trim_poly(Mesh(),[ep0,ep1],z+.17,z+.27,.43,'coping').build(
                            '东窄翼水平沿带',f'{lid}.east.road-belt','Outer walls','moulding',ROOF,
                            'photo_estimated',None,lid)
                continue
            if i==14:
                split=linepoint(a,b,11.85)
                pair=[(a,split,3,.71,'lake'),(split,b,5,.59,'court-wing')]
            else:
                n={9:0,10:2,11:3,12:0,13:0,15:0,16:0,17:8,18:1,19:0,21:0,22:0}.get(i,0)
                pair=[(a,b,n,.69,f'edge{i:02d}')]
            for aa,bb,n,ratio,name in pair:
                sill=z+(.86 if lid=='L1' and i in [10,11,14] else 1.02)
                head=z+2.55 if i!=17 else z+2.43
                openings=bays(aa,bb,n,sill,head,'wide' if i in [10,11] else 'window',ratio)
                shell_openings(f'{lid}.facade.{name}',aa,bb,z,top,openings,lv=lid)
        fs=Mesh()
        trim_poly(fs,p[9:21],z-.13,z+.032,.47,'coping')
        trim_poly(fs,p[21:24],z-.13,z+.032,.47,'coping')
        trim_poly(fs,p[9:21],top-.105,top,.34,'sill')
        fs.build('西北与短翼分层压边',f'{lid}.outer.edge-course','Outer walls','moulding',ROOF,'inferred',None,lid)

def upper_wings():
    for lid,top in [('L4',30.08),('L5',33.48)]:
        z=LEVEL[lid]
        for m,ring in enumerate(DATA['upper_walls'][lid]['outside']):
            crown=Mesh()
            for j,(a,b) in enumerate(zip(ring,ring[1:])):
                ln=hypot(b[0]-a[0],b[1]-a[1])
                if ln<.055:
                    continue
                su=(a[0]+b[0])/2
                ss=(a[1]+b[1])/2
                n=max(1,round(ln/(3.55 if ss<5 else 4.1))) if ln>=2.85 else 0
                hgt=(z+.87,z+2.56) if ss<5.5 or su<6 else (z+1.05,z+2.44)
                openings=bays(a,b,n,*hgt,'window',.66 if ss<5 else .60)
                shell_openings(f'{lid}.upper.{m:02d}.{j:02d}',a,b,z,top,openings,lv=lid,refs=('A-01','A-05','A-06','A-11'))
                crown.panel(a,b,z+.27,z+.35,.357,'sill')
                crown.panel(a,b,top-.106,top+.037,.39,'coping')
            crown.build('退台外墙层线与压边',f'{lid}.upper-course.{m:02d}','Outer walls','moulding',ROOF,'inferred',None,lid)
    court=DATA['inner_court']
    for lid,top in [('L1',19.37),('L2',23.08),('L3',26.63),('L4',30.06),('L5',33.45)]:
        z=LEVEL[lid]
        for i in [0,6,7,8,9]:
            a,b=court[i],court[i+1]
            if i==0:
                a=linepoint(a,b,4.25) if lid=='L1' else a
                b=(27.98,15.40)
            if hypot(b[0]-a[0],b[1]-a[1])<.105:
                continue
            if i==0 and lid=='L1':
                # Real sightline under the circular return remains open towards the courtyard.
                openings=[(1.3,4.85,z,z+2.62,'air')]
            else:
                n=(5 if i in (6,7,8) else 2)
                openings=bays(a,b,n,z+.76,z+2.43,'window',.61,.23)
            shell_openings(f'{lid}.court.edge{i:02d}',a,b,z,top,openings,lv=lid,refs=('A-03','A-04','A-05','A-06','A-11'))

def grout_portico(us1,us2,return_z):
    z0,z1=return_z
    struct=Mesh(); tile=Mesh()
    struct.block(us1,5.78,z0,us2,29.53,z1,'tile')
    face=us2+.004
    for k in range(181):
        s=5.83+k*.1308
        tile.block(face,s,z0+.075,face+.005,s+.011,z1-.047,'sill')
    for j in range(6):
        z=z0+.109+j*.132
        tile.block(face-.005,5.78,z,face+.002,29.53,z+.011,'joint')
    struct.block(us2+.006,5.78,z0+.215,us2+.028,29.53,z0+.241,'letter')
    struct.block(us2-.08,5.72,z1-.06,us2+.086,29.60,z1+.065,'coping')
    struct.block(us1-.09,5.68,z0-.05,us2+.09,29.58,z0+.058,'beam')
    struct.build('东门白釉题字横带与檐口', 'east.signband','Entrance','beam',EXTERIOR,'photo_estimated','obstacle','L1',anchor=True)
    tile.build('釉面砖导缝和收口', 'east.signband-joints','Entrance','moulding',EXTERIOR,'photo_estimated',None,'L1')

def main_entrance():
    z=LEVEL['L1']; zz=LEVEL['L2']
    ceiling=18.77
    fascia=Mesh().block(35.75,7.37,18.73,41.07,28.38,19.05,'beam')
    fascia.block(35.34,7.42,22.89,41.36,28.42,23.41,'beam')
    fascia.block(40.99,7.35,23.42,41.52,28.49,23.54,'coping')
    fascia.build('入口双层深檐板及出挑滴水','east.portico.soffit','Entrance','beam',EXTERIOR,'photo_estimated','obstacle','L2')
    grout_portico(40.77,41.10,(18.89,20.08))
    fascia2=Mesh().block(40.95,6.81,22.94,41.46,28.74,23.47,'tile')
    fascia2.block(40.89,6.72,22.92,41.63,28.80,23.034,'coping')
    fascia2.block(41.47,6.83,23.17,41.51,28.70,23.196,'letter')
    fascia2.build('上廊连续檐口及水平线','east.upper-fascia','Entrance','moulding',EXTERIOR,'photo_estimated',None,'L3')
    stand=Mesh().block(40.81,7.55,20.08,41.02,28.32,20.49,'tile')
    stand.block(40.76,7.48,20.44,41.08,28.39,20.54,'coping')
    stand.build('楼上前廊的实体护墙压边','east.upper-guard','Entrance','railing',EXTERIOR,'photo_estimated','obstacle','L2')
    for i,s in enumerate(PLAN['main_entry']['column_axes_architecture_s_m']):
        u=40.20+(s-8.)*.019
        for lid,bottom,top in [('L1',z,18.79),('L2',zz,22.94)]:
            m=Mesh()
            m.rod((u,s,bottom),(u,s,top),.350,'column',24)
            m.rod((u,s,bottom),(u,s,bottom+.125),.389,'column_base',32)
            m.rod((u,s,top-.145),(u,s,top),.379,'column',28)
            for j in range(20):
                h=bottom+.17+j*.138
                if h+.007<top-.157:
                    m.torus_strip((u,s),.345,.365,h,h+.008,n=28,mat='joint')
            for jj in range(18):
                a=jj*2*pi/18
                dx,dy=cos(a),sin(a)
                m.rod((u+.353*dx,s+.353*dy,bottom+.12),(u+.353*dx,s+.353*dy,top-.14),.0048,'joint',5)
            m.block(u-.44,s-.43,top-.168,u+.44,s+.43,top+.065,'beam')
            m.build('东门粉砖圆柱与柱础托座',f'{lid}.east.entry-column-{i+1:02d}','Entrance','column',
                    EXTERIOR,'photo_estimated','obstacle',lid,anchor=(i==0 and lid=='L1'))
    for tag, s_list in [('north',[(36.45,15.19),(36.47,14.25),(36.62,13.16),(37.0,12.11),(37.42,11.21),(38.15,10.42),(39.02,9.68),(40.44,8.22)]),
                        ('south',[(36.45,20.0),(36.48,20.96),(36.64,21.95),(36.98,22.94),(37.54,23.88),(38.31,24.74),(39.19,25.58),(40.63,27.20)])]:
        shell=trim_poly(Mesh(),s_list,z,ceiling,.28,'tile')
        shell.build('门侧凹入弧墙',f'east.entry-splay.{tag}','Entrance','wall',EXTERIOR,'photo_estimated','obstacle','L1')
        ribs=Mesh()
        for k in range(11):
            h=z+.15+k*.235
            trim_poly(ribs,s_list,h,h+.011,.303,'joint')
        ribs.build('弧墙连续水平砖带',f'east.entry-splay.{tag}-courses','Entrance','moulding',EXTERIOR,'photo_estimated',None,'L1')
        up=trim_poly(Mesh(),s_list,zz,22.90,.25,'tile')
        up.build('廊内上层弧形回墙',f'east.entry-upper-splay.{tag}','Entrance','wall',EXTERIOR,'inferred','obstacle','L2')
    portal=Mesh()
    inner=36.48
    lo,hi=15.28,19.92
    portal.block(inner-.13,lo-.13,z,inner+.13,lo+.13,z+2.86,'shadow')
    portal.block(inner-.13,hi-.13,z,inner+.13,hi+.13,z+2.86,'shadow')
    portal.block(inner-.13,lo-.13,z+2.67,inner+.13,hi+.13,z+2.91,'shadow')
    for s in (15.66,19.53):
        portal.block(inner-.10,s-.046,z+.012,inner+.10,s+.046,z+2.52,'steel')
    for i,(a,b) in enumerate([(lo+.12,15.60),(19.60,hi-.12)]):
        portal.block(inner-.025,a,z+.055,inner+.025,b,z+2.62,'glass')
    portal.block(inner-.04,lo+.14,z+2.54,inner+.045,hi-.14,z+2.66,'glass')
    portal.build('凹入式内套口及两侧实玻璃框','east.entry.glass-portal','Entrance','door',
                 EXTERIOR,'photo_estimated','obstacle','L1',anchor=True)
    leaves=Mesh()
    for i,s in enumerate((15.67,19.54)):
        u0,u1=35.46,36.33
        leaves.block(u0,s-.036,z+.07,u1,s+.032,z+2.39,'glass')
        leaves.block(u0-.048,s-.065,z+.02,u0+.008,s+.065,z+2.48,'steel')
        leaves.block(u1-.02,s-.06,z+.02,u1+.065,s+.06,z+2.48,'steel')
        leaves.block(u0,s-.06,z+.03,u1,s+.06,z+.09,'steel')
        leaves.block(u0,s-.06,z+2.37,u1,s+.06,z+2.46,'steel')
        leaves.rod((u0+.19,s-.11,z+.83),(u0+.19,s-.11,z+1.06),.022,'steel',10)
    leaves.build('首层可编辑开启玻璃扇','east.entry.open-leaves','Entrance','door',EXTERIOR,'photo_estimated','obstacle','L1')
    canopy_light=Mesh()
    for u in (37.28,39.48):
        for s in (10.72,14.57,17.63,20.40,24.80):
            canopy_light.rod((u,s,18.687),(u,s,18.738),.102,'light',18)
    canopy_light.build('东檐嵌灯与支承','east.entry.downlights','Entrance','equipment',EXTERIOR,'photo_estimated',None,'L1')
    for i,c in enumerate('熊德龙学生活动中心'):
        text_mesh(c,(41.153,23.68-1.52*i,19.356),.665,f'east.sign.{i+1:02d}','Entrance','east',EXTERIOR)
    plate=Mesh().block(41.105,17.33,19.75,41.191,17.88,19.996,'screen')
    plate.build('楼牌实体底板','east.entry.number-plate','Entrance','sign',EXTERIOR,'photo_estimated',None,'L1')
    text_mesh('301',(41.204,17.608,19.875),.272,'east.entry.number-characters','Entrance','east',EXTERIOR,'light')

def roof_build():
    z=LEVEL['L1']
    for lid,zone,mat in [('L3','R3','roof_south'),('L4','R4','membrane'),('L5','R5','roof')]:
        row=DATA['roofs'][zone]
        for n,area in enumerate(row['area']):
            zr=row['z_m']
            slab=Mesh().prism(area,zr-.24,zr,mat)
            slab.build('分段实屋面板',f'{zone}.deck.{n:02d}','Roof','roof',ROOF,'photo_estimated','support',lid,
                       anchor=zone=='R5' and n==0, roof_zone=zone)
            parapet=Mesh()
            for ring_index,ring in enumerate(area['rings']):
                if ring_index and len(ring)>60:
                    continue
                ring=ring+ring[:1]
                for a,b in zip(ring,ring[1:]):
                    if hypot(b[0]-a[0],b[1]-a[1])<.08:
                        continue
                    parapet.panel(a,b,zr+.015,zr+.64,.18,'tile')
                    parapet.panel(a,b,zr+.61,zr+.72,.24,'coping')
            parapet.build('屋面分段女儿墙和压顶',f'{zone}.parapet.{n:02d}','Roof','parapet',ROOF,'inferred','obstacle',lid)
    cen=(30.6,10.2)
    for k,lid in enumerate(('L1','L2','L3','L4','L5')):
        z0=LEVEL[lid]
        z1=([LEVEL[x] for x in ('L2','L3','L4','L5')]+[33.78])[k]
        fw=Mesh(); fg=Mesh()
        start,end=1.77,4.02
        for j in range(9):
            a=start+(end-start)*j/9
            b=start+(end-start)*(j+1)/9
            m=(b-a)*.15
            for zlo,zhi in [(z0,z0+1.08),(z0+2.47,z1)]:
                fw.torus_strip(cen,4.90,5.18,zlo,zhi,a,b,n=7,mat='tile')
            for aa,bb in [(a,a+m),(b-m,b)]:
                fw.torus_strip(cen,4.90,5.18,z0+1.08,z0+2.47,aa,bb,n=4,mat='tile')
            fg.torus_strip(cen,5.015,5.054,z0+1.13,z0+2.40,a+m,b-m,n=6,mat='glass')
            fg.torus_strip(cen,4.99,5.16,z0+1.055,z0+1.12,a+m,b-m,n=6,mat='sill')
        fw.build('圆塔庭侧弧墙和竖向开口',f'{lid}.tower.drum','Tower','wall',ROOF,'photo_estimated','obstacle',lid)
        fg.build('圆塔弧窗收口',f'{lid}.tower.window','Tower','window',ROOF,'inferred','obstacle',lid)
    stone=Mesh().torus_strip(cen,4.68,5.37,33.54,33.95,n=60,mat='coping')
    stone.torus_strip(cen,4.68,5.45,33.87,34.015,n=64,mat='sill')
    stone.torus_strip(cen,4.87,5.08,33.96,34.23,n=64,mat='tile')
    stone.build('圆塔锥顶筒体圈梁及浮出压檐','tower.circular-corona','Roof','roof',ROOF,'photo_estimated',None,'L5')
    cap=Mesh().lathe(cen,[(5.06,34.11),(5.07,34.21),(4.62,34.35),(3.87,35.04),(2.80,36.01),(1.65,37.12),
                         (.72,38.06),(.12,38.68),(.058,38.84)],'tower_tile',n=72)
    cap.rod((cen[0],cen[1],38.72),(cen[0],cen[1],39.11),.068,'steel',10,tip=.046)
    cap.build('小红帽圆锥盖与顶针','tower.cone-cap','Roof','roof',ROOF,'photo_estimated',None,'L5',anchor=True)
    seams=Mesh()
    for i in range(30):
        t=2*pi*i/30
        p=[]
        for r,h in [(4.93,34.22),(4.58,34.42),(3.86,35.08),(2.8,36.05),(1.66,37.17),(.135,38.71)]:
            p.append((cen[0]+r*cos(t),cen[1]+r*sin(t),h))
        for a,b in zip(p,p[1:]):
            seams.rod(a,b,.019,'column_base',6)
    seams.build('圆锥构造折缝','tower.cone-seams','Roof','moulding',ROOF,'inferred',None,'L5')
    cap2=Mesh()
    u0,u1,s0,s1=24.3,29.9,51.7,56.15
    for u in (u0+.22,u1-.22):
        for s in (s0+.22,s1-.22):
            cap2.block(u-.085,s-.085,28.75,u+.085,s+.085,30.29,'steel')
    cap2.build('南弧翼小四坡架实体支柱','south.hip-posts','Roof','column',ROOF,'photo_estimated','obstacle','L3')
    roof=Mesh().append([(u0,s0,30.29),(u1,s0,30.29),(u1,s1,30.29),(u0,s1,30.29),
                        (u0+1.83,(s0+s1)/2,31.43),(u1-1.83,(s0+s1)/2,31.43),
                        (u0,s0,30.17),(u1,s0,30.17),(u1,s1,30.17),(u0,s1,30.17)],
                       [(0,1,5,4),(1,2,5),(2,3,4,5),(3,0,4),(6,9,8,7),(7,8,2,1),(8,9,3,2),(9,6,0,3),(6,7,1,0)],'tower_tile')
    roof.build('南外廊四坡小顶', 'south.hip-cap','Roof','roof',ROOF,'photo_estimated',None,'L3')
    services=Mesh()
    for u,s,z in [(2.71,29.6,30.32),(14.7,32.8,30.32),(29.4,39.5,28.75),(35.65,41.85,28.75),
                  (36.35,17.5,33.55),(5.1,1.92,33.55),(13.2,2.38,33.55)]:
        services.block(u-.37,s-.30,z,u+.37,s+.30,z+.44,'steel')
        services.block(u-.43,s-.37,z+.43,u+.43,s+.37,z+.48,'coping')
    services.build('屋面设备矮座','roof.vent-blocks','Roof','equipment',ROOF,'inferred')

def entry_paving():
    opening=(14.65,20.60)
    a,b=opening
    m=Mesh().wedge([(43.0,a),(57.53,a),(57.53,b),(43.0,b)],
                   [15.216,15.231,15.231,15.216],[15.327,15.342,15.342,15.327],'paving')
    m.build('园东路至门庭的坡向铺地','site.east.road-approach','Site','site',('A-02','A-04','A-07','A-11'),
            'inferred','support','L1')
    for j,(u0,u1,z1) in enumerate([(42.17,43.01,15.445),(41.34,42.17,15.56)]):
        blk=Mesh().block(u0,a,15.19,u1,b,z1,'beam')
        blk.build('东门室外实台阶',f'site.east.entry-step.{j+1}','Site','stair',EXTERIOR,'photo_estimated','support','L1')
    for j,r in enumerate(DATA['ground']['entry_landing_extension']):
        Mesh().prism(r,15.43,LEVEL['L1'],'paving').build('东门最上一级及门前坪',f'site.east.landing.{j:02d}',
                                                                             'Site','site',EXTERIOR,'inferred','support','L1')
    add_contact('entry_paving',(45.8,17.6,15.327+(45.8-43.0)*.015/(57.53-43.0)))
    add_contact('entry_top_tread',(41.70,17.6,15.56))
    add_path('EastRoad_to_101','L1',[
        (57.25,17.6,15.3417),(47.3,17.6,15.3314),(43.33,17.6,15.3273),
        (42.55,17.6,15.445),(41.76,17.6,15.56),(41.22,17.6,15.68),
        (39.88,17.6,15.68),(36.5,17.6,15.68),(33.05,17.6,15.68),(32.72,21.6,15.68),
        (32.72,24.0,15.68),(11.4,24.0,15.68),(11.4,25.10,15.68)
    ],.22)

def groundwork():
    site=Mesh().skin(DATA['terrain_patch'],'ground')
    site.build('冻结 TIN 局部可衔接显示地形','site.display.patch','Site','site',('A-07',),'inferred','support',anchor=True)
    Mesh().skin(DATA['terrain_review_context'],'border_ground').build(
        '地形审阅借景','context.frozen.terrain','Context only','context',('A-07',),'documented')
    for row in DATA['contacts']:
        u,s,_=row['design_architecture_xyz_m']
        if row['id'] in {'east_approach','door_approach'}:
            continue
        add_contact(row['id'],(u,s,grade_top(u,s)))
    foot=DATA['outer_foot']
    concrete=Mesh()
    for a,b in zip(foot,foot[1:]):
        um=(a[0]+b[0])/2; sm=(a[1]+b[1])/2
        if um>39.0 and 8.3<sm<27.24:
            continue
        concrete.panel(a,b,14.71,15.43,.50,'concrete')
    concrete.build('外墙可编辑承台和地面下基脚','site.foundation.shoe','Site','foundation',('A-07','A-11'),'inferred','obstacle')
    court_z=15.49
    for i,area in enumerate(DATA['ground']['court']):
        Mesh().prism(area,15.13,court_z,'terrazzo').build('开敞庭院实铺面',f'courtyard.paving.{i:02d}',
                                                        'Site','site',ROOF,'photo_estimated','support','L1')
    apron=Mesh()
    for u0,u1,s0,s1 in [(10.4,13.85,9.2,13.6),(17.15,21.2,12.16,17.8)]:
        apron.block(u0,s0,15.48,u1,s1,15.84,'sill')
        apron.block(u0+.17,s0+.17,15.83,u1-.17,s1-.17,15.87,'soil')
    apron.build('中庭植物池与土面','courtyard.planters','Site','site',ROOF,'inferred','obstacle','L1')
    for j,(u,s,h) in enumerate([(12.04,11.3,3.60),(19.15,14.68,4.61),(19.82,16.8,2.73)]):
        flora=Mesh().rod((u,s,15.86),(u,s,15.86+h*.82),.122,'wood_dark',13,tip=.058)
        for t in range(7):
            a=t*2*pi/7
            uc=u+cos(a)*.73; sc=s+sin(a)*.73
            flora.rod((u,s,15.86+h*.46),(uc,sc,15.86+h*.69),.053,'wood_dark',8,tip=.03)
            flora.lathe((uc,sc),[(.06,15.86+h*.63),(.55,15.86+h*.67),(.72,15.86+h*.77),(.37,15.86+h*.94),(.055,15.86+h)],'leaf',11)
        flora.build('中庭可编辑植栽',f'courtyard.plant.{j:02d}','Site','site',ROOF,'inferred')
    for tag,cl in [('south_terrace','南湖侧弧廊'),('west_terrace','西南短翼外廊')]:
        for n,area in enumerate(DATA['ground'][tag]):
            Mesh().prism(area,15.37,15.64,'concrete').build(cl+'地坪',f'site.{tag}.base.{n:02d}',
                              'Site','site',ROOF,'photo_estimated','support','L1')
    piers=Mesh()
    guard=Mesh()
    previous=None
    for k,p in enumerate(DATA['south_arc']):
        u,s=p
        dx,dy=u-30.2,s-49.48
        l=hypot(dx,dy)
        pp=(u+.91*dx/l,s+.91*dy/l)
        if previous:
            guard.panel(previous,pp,15.648,15.853,.17,'tile')
            guard.rod((*previous,16.645),(*pp,16.645),.041,'steel',10)
        if k%4==0:
            guard.rod((*pp,15.83),(*pp,16.65),.035,'steel',10)
            base=grade_top(*pp)
            piers.rod((*pp,base-.075),(*pp,15.425),.217,'concrete',18)
            if k in (8,20,28):
                add_contact(f'lake_terrace_pier_{k}',(*pp,base))
        previous=pp
    guard.build('南端弧廊勒脚和实体护栏','site.south.lake-rail','Site','railing',ROOF,'photo_estimated','obstacle','L1')
    piers.build('湖侧弧廊实落座基础','site.south.terrace-piers','Site','foundation',ROOF,'inferred','obstacle','L1')
    entry_paving()
