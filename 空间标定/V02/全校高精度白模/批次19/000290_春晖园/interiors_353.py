"""Room-specific fit-out and traversable entries for the spring hall."""
import math

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union

from geometry_353 import (Geometry, AERIAL, DORM, INF, INT, SITE, point_xyz, panels, frame,
                          open_leaf, rect, unit, perp, vector)
from architecture_353 import level_group


class Frame2D:
    def __init__(self, origin, direction, forward=None):
        self.origin=vector(origin);self.u=unit(direction);self.v=perp(self.u)
        if forward is not None and np.dot(self.v,forward)<0:self.v=-self.v

    def at(self,x,y):
        return self.origin+self.u*x+self.v*y

    def box(self,g,x,y,z,w,d,h,material):
        g.box(self.at(x,y),z,(w,d,h),material,self.u)


def chair(g,pos,tangent,z,material='wood'):
    direction=unit(tangent); side=perp(direction); pos=vector(pos)
    g.box(pos,z+.415,(.408,.406,.046),material,direction)
    for x in (-1,1):
        for y in (-1,1):g.box(pos+direction*x*.163+side*y*.164,z,(.039,.039,.422),'frame',direction)
    for x in (-1,1):g.box(pos+direction*x*.165-side*.171,z+.459,(.036,.040,.38),'frame',direction)
    g.box(pos-side*.174,z+.73,(.36,.04,.104),material,direction)


def dining_set(g,c,u,z,style):
    f=Frame2D(c,u); width,depth=(1.26,.71) if not style else (1.42,.74)
    f.box(g,0,0,z+.71,width,depth,.045,'wood')
    for j in (-1,1):
        for k in (-1,1): f.box(g,j*(width*.5-.12),k*(depth*.5-.10),z,.055,.060,.712,'frame')
    for j in (-1,1):
        chair(g,f.at(j*.322,-.59),u,z)
        chair(g,f.at(j*.322,.59),-vector(u),z)
    return 4


def basin(g,c,u,z,w=1.20,depth=.60,parts=2):
    f=Frame2D(c,u); f.box(g,0,0,z+.65,w,depth,.10,'metal')
    f.box(g,0,0,z+.75,w,depth,.037,'metal')
    for side in (-1,1):
        for edge in (-1,1):f.box(g,side*(w*.5-.07),edge*(depth*.5-.06),z,.044,.044,.77,'metal')
    for side in (-1,1):f.box(g,0,side*(depth*.5-.043),z+.79,w,.081,.118,'metal')
    for i in range(parts+1):
        x=w*(i/parts-.5); f.box(g,x*.96,0,z+.785,.061,depth-.10,.122,'metal')
    for i in range(parts):
        x=w*((i+.5)/parts-.5)
        g.cylinder(f.at(x,-depth*.40),z+.906,.026,.273,'metal',14)
        g.beam3(point_xyz(f.at(x,-depth*.40),z+1.173),point_xyz(f.at(x,-depth*.1),z+1.173),.033)
        g.cylinder(f.at(x,-depth*.1),z+1.126,.024,.051,'metal',12)
        g.cylinder(f.at(x,0),z+.788,.052,.009,'dark',14)


def cabinet(g,c,u,z,w,d,h, doors=2,material='metal'):
    f=Frame2D(c,u);f.box(g,0,0,z+.065,w,d,h-.065,material)
    for x in (-1,1):
        for y in (-1,1): f.box(g,x*(w*.48-.04),y*(d*.45-.035),z,.07,.075,.076,'dark')
    for i in range(doors):
        x=w*((i+.5)/doors-.5)
        f.box(g,x,-d*.505,z+.105,w/doors-.022,.018,max(.10,h-.15),'cream' if material=='wood' else 'fixture')
        f.box(g,x+w/doors*.27,-d*.54,z+(h*.63 if h>1 else .51),.025,.043,min(.16,h*.25),'dark')


def rack(g,c,u,z,w=1.37,depth=.44,h=1.75):
    f=Frame2D(c,u)
    for side in (-1,1):
        for r in (-1,1):f.box(g,side*(w*.5-.035),r*(depth*.5-.035),z,.033,.033,h,'metal')
    for i in range(4):
        f.box(g,0,0,z+.16+(h-.32)*i/3,w,depth,.028,'metal')
        for side in (-1,1):f.box(g,0,side*depth*.464,z+.18+(h-.32)*i/3,w,.028,.085,'metal')


def worktable(g,c,u,z,w=1.35,depth=.64,h=.86):
    f=Frame2D(c,u);f.box(g,0,0,z+h-.051,w,depth,.051,'metal'); f.box(g,0,0,z+.14,w-.06,depth-.065,.033,'metal')
    for a in (-1,1):
        for b in (-1,1):f.box(g,a*(w*.5-.052),b*(depth*.5-.048),z,.043,.043,h-.049,'metal')


def pot(g, c, z, radius=.24, tall=.26):
    c=vector(c); g.cylinder(c,z,radius*.88,tall,'metal',20,top_radius=radius)
    g.cylinder(c,z+tall,radius*1.025,.028,'frame',20,top_radius=radius*.99)
    g.cylinder(c,z+tall+.026,radius*.94,.026,'metal',20,top_radius=radius*.69)
    g.cylinder(c,z+tall+.052,.043,.045,'dark',12)
    for s in (-1,1):g.box(c+[s*(radius-.025),0],z+tall-.055,(.17,.055,.027),'dark')


def range_and_hood(g,c,u,z,width,mode='hot'):
    f=Frame2D(c,u);cabinet(g,c,u,z,width,.69,.77,doors=3)
    f.box(g,0,0,z+.77,width+.03,.72,.075,'metal')
    for i in range(3):
        x=width*(i-1)*.27; g.cylinder(f.at(x,0),z+.842,.16,.036,'dark',16)
        if mode in ('soup','fish') or i!=1:pot(g,f.at(x,0),z+.878,.17 if i==0 else .22,.22+i*.015)
        f.box(g,x,-.37,z+.76,.063,.034,.050,'frame')
    f.box(g,0,0,z+1.97,width+.36,.92,.13,'metal')
    f.box(g,0,0,z+2.11,width+.20,.74,.25,'metal')
    f.box(g,0,.16,z+2.36,.38,.37,.39,'metal')
    f.box(g,0,.28,z+2.71,width*.92,.31,.255,'metal')


def counter(g,c,u,z,width,warm=True):
    f=Frame2D(c,u)
    cabinet(g,c,u,z,width,.72,.86,doors=max(2,round(width/1.0)))
    f.box(g,0,.0,z+.853,width+.16,.78,.071,'metal')
    f.box(g,0,-.42,z+.872,width+.20,.135,.049,'metal')
    if warm:
        n=max(2,int(width/.52)); margin=width/n
        for j in range(n):
            x=width*((j+.5)/n-.5)
            f.box(g,x,.12,z+.938,margin*.77,.305,.015,'metal')
            for sg in (-1,1):
                f.box(g,x+sg*margin*.39,.12,z+.94,.026,.34,.053,'metal')
                f.box(g,x,.12+sg*.17,z+.94,margin*.79,.024,.053,'metal')
                f.box(g,x,.12+sg*.168,z+.990,margin*.85,.047,.013,'metal')
    f.box(g,width*.40,-.06,z+.95,.16,.091,.15,'frame')
    f.box(g,width*.40,-.098,z+1.005,.11,.011,.089,'glass')


def restroom(g,c,u,z,w,d):
    f=Frame2D(c,u)
    for x in (-w*.22,w*.22):
        p=f.at(x,d*.22);g.cylinder(p,z,.194,.36,'fixture',20,top_radius=.217)
        g.box(p+f.v*.114,z+.30,(.35,.148,.24),'fixture',u)
        g.cylinder(p-f.v*.08,z+.357,.195,.044,'cream',18,top_radius=.18)
    basin(g,f.at(-w*.22,-d*.24),u,z,w=min(1.16,w*.50),depth=.49,parts=2)
    f.box(g,-w*.22,-d*.46,z+1.05,min(1.10,w*.5),.035,.70,'glass')
    f.box(g,w*.34,-d*.31,z,.28,.29,.58,'dark')


def dorm_fitout(project,level,room,bay,entry):
    group=level_group(level); z=project.levels[level]; a,b=bay['front']; c,d=bay['back']
    gate=entry['gateway']; inward=entry['in']; f=Frame2D(gate,b-a,inward)
    rear_mid=(c+d)*.5; rear_axis=unit(d-c)
    fit=bay['polygon'].buffer(-.092,join_style='mitre')
    depth=bay['depth']; blocked=[rect(gate+inward*.50,f.u,.88,1.04)]

    def candidates(width,deep,preferred,allowed,clear=.035,limit=1):
        x0,y0=preferred; scores=[]
        transverse=sorted(set([x0,*np.arange(-3.9,3.95,.22).tolist()]))
        long=sorted(set([y0,*np.arange(.43,depth+.25,.22).tolist()]))
        obstacles=unary_union(blocked).buffer(clear)
        for rotated in allowed:
            for x in transverse:
                for y in long:
                    scores.append(((x-x0)**2+(y-y0)**2+rotated*.105,rotated,x,y))
        valid=[]
        for cost,rotated,x,y in sorted(scores):
            axis=f.v if rotated else f.u; loc=f.at(x,y); box_=rect(loc,axis,width,deep)
            if fit.covers(box_) and not obstacles.intersects(box_):
                valid.append((cost,loc,axis,box_))
                if len(valid)>=limit:break
        return valid

    def choose(width,deep,preferred,allowed=(0,1),clear=.035):
        options=candidates(width,deep,preferred,allowed,clear)
        if not options:raise ValueError(f'Clear footprint unavailable for {room} {width} × {deep}')
        _,loc,axis,box_=options[0]
        blocked.append(box_)
        return loc,axis,box_

    # Check the two mattresses and bath together against the surveyed bay rather than extending furnishings past a curved wall.
    if not hasattr(project,'dorm_fit'):project.dorm_fit={}
    slot=room[3:]
    if slot not in project.dorm_fit:
        first=candidates(.87,1.98,(-1.17,depth-1.13),(0,1),.010,55)
        second=candidates(.87,1.98,(1.17,depth-1.13),(0,1),.010,55)
        bathrooms=candidates(1.03,1.43,(-1.10,.98),(0,1),.012,65)
        solution=None
        for bath in bathrooms:
            ba=bath[3]
            for left in first:
                if left[3].distance(ba)<.025:continue
                for right in second:
                    if right[3].distance(ba)>=.025 and right[3].distance(left[3])>=.04:
                        cost=bath[0]+left[0]+right[0]
                        if solution is None or cost<solution[0]:solution=(cost,bath,left,right)
                        break
        if solution is None:raise ValueError(f'Two 1.95 m mattresses and bathroom do not fit {room}')
        project.dorm_fit[slot]=solution[1:]
    bath,left,right=project.dorm_fit[slot]
    bath_c,bath_dir,bath_area=bath[1:]
    beds_plan=[left[1:],right[1:]]
    blocked.extend([bath[3],left[3],right[3]])
    bf=Frame2D(bath_c,bath_dir); side=1 if np.dot(gate-bath_c,bf.u)>0 else -1
    pts=[bf.at(-.515,-.715),bf.at(.515,-.715),bf.at(.515,.715),bf.at(-.515,.715)]
    wetwalls,wetdoor=Geometry(),Geometry()
    for index,(p,q) in enumerate(zip(pts,pts[1:]+pts[:1])):
        center_edge=(p+q)*.5
        if index==(1 if side==1 else 3):
            panels(p,q,z,2.40,.094,wetwalls,[(.715,.69,0,2.02)],'cream')
        else:
            wetwalls.between(p,q,z,.094,2.40,'cream')
    wetpos=bf.at(side*.515,0); w_in=-side*bf.u
    blocked.append(rect(wetpos-w_in*.28,bf.v,.72,.68))
    frame(wetdoor,wetpos,bf.v,z,.69,2.02,'door',depth=.064)
    open_leaf(wetdoor,wetpos,bf.v,z,.69,1.98,opening_side=1 if np.dot(perp(bf.v),w_in)>0 else -1)
    wetroom=project.room(room+'-WC',level,'独立卫生间','bathroom',source=(DORM,INF),area=bath_area.area)
    project.add(room+'_bath_partitions',wetwalls,'wall',group,source=(DORM,INF),walk='obstacle')
    project.add(room+'_bath_door',wetdoor,'door',group,source=(DORM,INF),walk='obstacle')
    project.opening(wetroom,room+'_bathroom_door',wetpos,bf.v,.63,z,kind='bathroom',inward=w_in.tolist())
    wet=Geometry(); toilet=bf.at(-side*.23,.416); sink=bf.at(-side*.31,-.37)
    wet.cylinder(toilet,z,.161,.343,'fixture',18,top_radius=.174)
    wet.cylinder(toilet-bf.v*.022,z+.342,.168,.046,'cream',19)
    wet.box(toilet+bf.v*.12,z+.232,(.31,.105,.34),'fixture',bf.u)
    wet.box(sink,z+.035,(.305,.30,.725),'fixture',bf.u)
    wet.box(sink,z,(.258,.255,.055),'stone',bf.u)
    wet.cylinder(sink,z+.76,.148,.046,'fixture',18,top_radius=.133)
    wet.cylinder(sink+bf.v*.08,z+.806,.016,.13,'metal',12)
    shower=bf.at(-side*.468,.04)
    wet.cylinder(shower,z+.43,.019,1.454,'metal',12)
    wall_fix=bf.at(-side*.522,.04)
    for mount_z in (.638,1.556):
        wet.beam3(point_xyz(shower,z+mount_z),point_xyz(wall_fix,z+mount_z),.036,'metal')
        wet.box(wall_fix,z+mount_z-.043,(.075,.084,.086),'metal',bf.u)
    wet.beam3(point_xyz(shower,z+1.884),point_xyz(shower+bf.u*side*.235,z+1.884),.027)
    wet.cylinder(shower+bf.u*side*.234,z+1.857,.057,.029,'metal',12)
    wet.cylinder(bf.at(-side*.205,.015),z+.010,.043,.018,'dark',11)
    project.add(room+'_WC_vanity_toilet_and_shower',wet,'fixture',group,source=(DORM,INF),room=wetroom,walk='obstacle')

    furnishing=Geometry(); beds=Geometry(); mech=Geometry()
    initial_furniture=len(blocked)
    try:
        desks=[choose(.65,.82,(sign*.87,depth*.51),(0,1),.024) for sign in (-1,1)]
        position,cabinet_axis,_=choose(.42,.43,(.95,.84),(0,1),.020)
        loft=False
    except ValueError:
        del blocked[initial_furniture:]
        loft=True
        desks=[(center-axis*.11,axis,None) for center,axis,_ in beds_plan]
        position,cabinet_axis=beds_plan[0][0]+perp(beds_plan[0][1])*.70,beds_plan[0][1]
    for c,axis,_ in beds_plan:
        use=Frame2D(c,axis); lower=1.48 if loft else .107
        use.box(beds,0,0,z+lower,.86,1.97,.155,'wood')
        use.box(beds,0,0,z+lower+.155,.825,1.95,.135,'soft')
        use.box(beds,0,.684,z+lower+.293,.610,.342,.069,'cream')
        use.box(beds,0,.945,z+lower-.031,.864,.061,.365 if loft else .50,'wood')
        for x in (-.355,.355):
            for y in (-.81,.81):use.box(beds,x,y,z,.043,.048,lower+.02,'frame')
        if loft:
            for offset in (-.14,.13):
                use.box(beds,offset,-.947,z,.047,.043,lower+.24,'frame')
            for h in (.23,.48,.73,.98,1.23,1.48):
                use.box(beds,-.004,-.945,z+h,.302,.036,.041,'frame')
            use.box(beds,.395,.04,z+lower+.33,.046,1.64,.045,'frame')
            use.box(beds,-.395,.04,z+lower+.33,.046,1.64,.045,'frame')
    for c,axis,_ in desks:
        use=Frame2D(c,axis)
        use.box(furnishing,0,.204,z+.692,.635,.407,.045,'wood')
        for sx in (-.28,.28):use.box(furnishing,sx,.191,z,.044,.045,.69,'frame')
        use.box(furnishing,0,.338,z+.90,.622,.134,.062,'wood')
        use.box(furnishing,0,.349,z+1.10,.618,.12,.058,'wood')
        use.box(furnishing,0,.396,z+.724,.610,.029,.443,'wood')
        for sx in (-.273,.273):
            use.box(furnishing,sx,.335,z+.715,.039,.136,.455,'frame')
        chair(furnishing,use.at(0,-.217),axis,z)
    if loft:
        position,axis,_=beds_plan[0]; use=Frame2D(position,axis)
        cabinet(furnishing,use.at(0,.686),axis,z,.66,.42,1.38,doors=2,material='wood')
    else:
        cabinet(furnishing,position,cabinet_axis,z,.414,.418,1.78,doors=1,material='wood')
    ctr=vector(fit.representative_point().coords[0]); airwall=rear_mid-inward*.113
    mech.box(airwall,z+2.07,(.654,.212,.236),'cream',rear_axis)
    mech.box(airwall-inward*.112,z+2.103,(.589,.013,.040),'dark',rear_axis)
    mech.box(ctr,z+2.42,(.121,.118,.18),'fixture',f.u)
    for r in (0,2.09,4.19):
        u=math.cos(r)*f.u+math.sin(r)*f.v
        mech.box(ctr+u*.18,z+2.407,(.328,.079,.027),'frame',u)
    project.add(room+'_two_beds',beds,'furniture',group,source=(DORM,INF),room=room,walk='obstacle')
    project.add(room+'_writing_and_storage',furnishing,'furniture',group,source=(DORM,INF),room=room,walk='obstacle')
    project.add(room+'_air_conditioning_and_fan',mech,'equipment',group,source=(DORM,INF),room=room)
    if level=='L3':
        project.layout.setdefault('residence_bases',{})[room[3:]]={'room_outline_xy':list(bay['polygon'].exterior.coords),
                                                              'furniture_design_metres':{'bed':[.87,1.98],'desk_zone':[.68,.86],'bath':[1.03,1.43]},
                                                              'fitout_footprints_xy':[list(q.exterior.coords) for q in blocked],'loft_beds':loft}


def rectangular_room(project,level,key,name,center,u,w,d,kind,*,door_width=.94,build=True):
    z=project.levels[level]; group=level_group(level); u=unit(u); f=Frame2D(center,u)
    area=rect(center,u,w,d)
    if not build:return area
    role='catering_'+kind
    rid=project.room(level+'-'+key,level,name,role,source=(INF,'CH353-WASH25'),area=area.area)
    g=Geometry(); door=Geometry()
    pts=[f.at(-w*.5,-d*.5),f.at(w*.5,-d*.5),f.at(w*.5,d*.5),f.at(-w*.5,d*.5)]
    for ix,(a,b) in enumerate(zip(pts,pts[1:]+pts[:1])):
        cuts=[(w*.5,door_width,0,2.10)] if ix==0 else []
        panels(a,b,z,2.80,.13,g,cuts,'cream')
    gate=f.at(0,-d*.5); frame(door,gate,u,z,door_width,2.10,'door',depth=.10);open_leaf(door,gate,u,z,door_width,2.08,opening_side=1)
    project.add(f'{rid}_partition',g,'wall',group,source=(INF,'CH353-WASH25'),walk='obstacle')
    project.add(f'{rid}_door_frame',door,'door',group,source=(INF,'CH353-WASH25'),walk='obstacle')
    project.opening(rid,rid+'_door',gate,u,door_width-.08,z,kind='service',inward=f.v.tolist())
    fixtures=Geometry()
    x=min(1.0,w*.24); y=d*.30
    if kind=='wash':
        basin(fixtures,f.at(-x,y),u,z,w=min(1.68,w*.42),parts=3)
        cabinet(fixtures,f.at(x,y),u,z,min(1.45,w*.41),.73,1.72,doors=2)
        f.box(fixtures,0,y-.76,z,.26,1.12,.028,'dark')
        for i in range(11): f.box(fixtures,0,y-1.29+i*.102,z+.028,.248,.021,.012,'metal')
        worktable(fixtures,f.at(-w*.37,-.08),f.v,z,w=min(1.10,d*.45))
    elif kind=='disinfect':
        cabinet(fixtures,f.at(-x,y),u,z,min(1.25,w*.41),.67,1.79,doors=2)
        basin(fixtures,f.at(x,y),u,z,w=min(1.33,w*.41),parts=2)
        rack(fixtures,f.at(w*.36,.0),f.v,z,min(1.16,d*.49))
    elif kind in ('receive','cold','store','garbage'):
        rack(fixtures,f.at(-x,y),u,z,min(1.33,w*.43))
        if kind=='cold':cabinet(fixtures,f.at(x,y),u,z,min(1.36,w*.42),.78,1.86,doors=2)
        elif kind=='garbage':
            for sx in (-1,1): fixtures.cylinder(f.at(sx*.43,y-.19),z,.24,.63,'frame',16,top_radius=.26)
        else:worktable(fixtures,f.at(x,y),u,z,min(1.25,w*.42))
    elif kind=='kitchen':
        range_and_hood(fixtures,f.at(-w*.14,y),u,z,min(2.14,w*.58))
        basin(fixtures,f.at(w*.35,0),f.v,z,min(1.28,d*.52))
    elif kind=='toilet':restroom(fixtures,center,u,z,w,d)
    elif kind=='change':
        cabinet(fixtures,f.at(-x,y),u,z,min(1.35,w*.43),.42,1.85,doors=3)
        worktable(fixtures,f.at(x,y),u,z,min(1.28,w*.40),.36,.49)
    elif kind=='office':
        worktable(fixtures,f.at(x,y),u,z,min(1.27,w*.43),.55,.74)
        chair(fixtures,f.at(x,y-.55),u,z)
        cabinet(fixtures,f.at(-x,y),u,z,min(1.05,w*.43),.38,1.68,doors=2,material='wood')
    else:dining_set(fixtures,f.at(0,.36),u,z,1)
    project.add(rid+'_verified_usage_fixtures',fixtures,'equipment',group,source=(INF,'CH353-WASH25',INT),room=rid,walk='obstacle')
    return area


def serving_row(project,level,key,center,tangent,width,mode,front_offset=.0):
    z=project.levels[level]; group=level_group(level); u=unit(tangent); f=Frame2D(center,u)
    rid=project.room(level+'-'+key,level,key+' 档口和后操作','food_service_stall',
                     source=(('CH353-OUTLETS25','CH353-OUTLETS26',INT,INF) if level=='L2' else ('CH353-REOPEN25',INT,INF)),area=width*4.05)
    shell=Geometry(); detail=Geometry(); equipment=Geometry()
    a,b=f.at(-width*.5,-2.03),f.at(width*.5,-2.03)
    bay_gap=min(width-.46,3.42)
    panels(a,b,z,2.96,.14,shell,[(width*.5,bay_gap,.88,2.39)],'cream')
    frame(detail,f.at(0,-2.092),u,z+.87,bay_gap,1.53,'serving',depth=.105,sections=2)
    detail.between(f.at(-width*.48,-2.13),f.at(width*.48,-2.13),z+2.445,.138,.32,'frame')
    digit=int(key[-1]); bars={1:'bc',2:'abdeg',3:'abcdg',4:'bcfg',5:'acdfg',6:'acdefg'}
    for char,x,y,ww,hh in (('a',0,.202,.126,.027),('b',.061,.157,.026,.083),('c',.061,.056,.026,.083),('d',0,.031,.13,.027),('e',-.061,.057,.026,.083),('f',-.061,.155,.026,.083),('g',0,.115,.126,.027)):
        if char in bars[digit]:
            f.box(detail,x,-2.208,z+2.477+y,ww,.030,hh,'cream')
    counter(equipment,f.at(0,-1.87),u,z,bay_gap-.10)
    for q in (-1,1):
        side_a=f.at(q*width*.50,-2.02);side_b=f.at(q*width*.50,2.02)
        shell.between(side_a,side_b,z,.135,2.97,'wall')
    a,b=f.at(width*.5,2.02),f.at(-width*.5,2.02)
    panels(a,b,z,2.90,.13,shell,[(width*.5,.91,0,2.11)],'cream')
    frame(detail,f.at(0,2.02),u,z,.91,2.11,'door',depth=.08)
    open_leaf(detail,f.at(0,2.02),u,z,.91,2.07,opening_side=-1)
    project.opening(rid,f'{rid}_staff_access',f.at(0,2.02),u,.83,z,kind='stall_service',inward=(-f.v).tolist())
    project.add(rid+'_stall_walls_with_cutout',shell,'wall',group,source=(INT,INF),state='photo_estimated',walk='obstacle')
    project.add(rid+'_sneeze_guard_frames',detail,'window',group,source=(INT,INF),state='photo_estimated',walk='obstacle')
    if mode=='service':
        worktable(equipment,f.at(width*.26,.64),f.v,z,min(1.45,width*.41))
        basin(equipment,f.at(-width*.29,.56),f.v,z,min(1.26,width*.38),parts=2)
    else:
        range_and_hood(equipment,f.at(-width*.21,.923),u,z,min(1.52,width*.48),mode)
        basin(equipment,f.at(width*.31,.64),f.v,z,min(1.05,width*.33),parts=1)
    project.add(rid+'_counter_pans_and_hot_work_line',equipment,'equipment',group,source=(INT,INF,'CH353-KITCHEN25'),room=rid,walk='obstacle')
    return rect(center,u,width,4.13)


def select_rooms(project,level,reserves,ideas):
    wall=project.forms['skirt_wall'].buffer(-.29)
    used=[]
    for key,title,center,angle,w,d,kind in ideas:
        q=math.radians(angle); u=(math.cos(q),math.sin(q)); origin=vector(center); f=Frame2D(origin,u)
        choices=[]
        mask=unary_union(reserves+used)
        for delta in ((0,0),(.7,0),(-.7,0),(0,.7),(0,-.7),(1.4,0),(-1.4,0),(0,1.4),(0,-1.4),(2.,0),(-2.,0),(.9,1.4),(-.9,1.4)):
            pos=f.at(*delta)
            for ratio in (1.,.9,.80):
                trial=rect(pos,u,w*ratio,d*ratio)
                prep=trial.buffer(.19)
                if wall.covers(prep) and (mask.is_empty or not mask.intersects(prep)):
                    choices.append((np.linalg.norm(delta)+2.5*(1-ratio),pos,ratio))
        if not choices:
            print('Room cannot fit at first study',level,key)
            continue
        _,where,frac=min(choices,key=lambda v:v[0]); candidate=rectangular_room(project,level,key,title,where,u,w*frac,d*frac,kind)
        used.append(candidate)
    return used


def restaurant(project,level,reserves):
    z=project.levels[level]; group=level_group(level); outer=project.forms['skirt_wall']; int_clip=outer.buffer(-.38)
    room=project.room(level+'-DINING',level,'主厅餐区', 'dining',state='documented',source=('CH353-REOPEN25',INT),area=outer.area)
    h=Geometry(); item=Geometry(); flags=Geometry(); queue_lanes=[]
    axis=unit(project.cad([685,1176])-project.cad([452,1372])); prep=[]
    if level=='L2':
        centers=[[688,1164],[645,1193],[595,1229],[548,1265],[501,1304],[454,1354]]
        for i,uv in enumerate(centers,1):
            mode={1:'hot',2:'service',3:'hot',4:'soup',5:'fish',6:'soup'}[i]
            c=project.cad(uv)
            prep.append(serving_row(project,level,f'S{i:02d}',c,axis,4.36,mode))
            queue_lanes.append(rect(c-perp(axis)*3.23,axis,4.35,2.36))
        ideas=[('COLLECT','楼层收餐与备品', (480.5,287.9),-15,3.1,3.4,'disinfect'),
               ('WC','公共卫生间',(479.4,294.6),-29,4.3,3.8,'toilet'),
               ('DINING-ROOM','餐厅包房',(479.1,270.4),-58,4.6,4.5,'private'),
               ('STAFF','员工就餐与休息',(477.0,297.0),0,3.8,3.3,'private')]
    else:
        centers=[[680,1172],[624,1211],[571,1255],[515,1304],[466,1356]]
        for i,uv in enumerate(centers,1):
            c=project.cad(uv); mode='service' if i not in (2,4) else 'hot'
            prep.append(serving_row(project,level,f'W{i:02d}',c,axis,4.17,mode))
            queue_lanes.append(rect(c-perp(axis)*3.21,axis,4.15,2.32))
        ideas=[('RECEIVE','收货备料间',(480.3,302.2),3,4.0,3.5,'receive'),
               ('STORE','餐厅干货库',(475.0,302.5),10,3.45,3.35,'store'),
               ('COLD','冷藏备品间',(477.9,295.2),-18,3.75,3.6,'cold'),
               ('WASH','餐具回收清洗间',(481.0,287.7),-12,4.1,3.75,'wash'),
               ('STERILE','餐具消毒保洁间',(480.2,281.4),-13,3.85,3.7,'disinfect'),
               ('WC','公共卫生间',(477.8,274.5),-16,3.92,3.75,'toilet'),
               ('CHANGE','员工更衣间',(446.0,282.8),-65,3.0,2.45,'change'),
               ('OFFICE','值班办公室',(448.4,278.7),-51,3.2,2.9,'office'),
               ('WASTE','保洁工具和清运间',(451.8,275.0),-45,3.0,2.5,'garbage'),
               ('HOT','热加工间',(475.5,291.2),0,4.2,4.10,'kitchen')]
    service=select_rooms(project,level,reserves+prep,ideas)
    mask=unary_union(reserves+prep+service+queue_lanes)
    hall_columns=Geometry(); shaft_masks=[]
    underside=project.levels['L2']-.22 if level=='L1' else project.sketch['roof']['court_deck_z_m']-.28
    for xy in ((457.25,280.15),(461.17,278.85),(468.43,278.66),(474.55,277.59),(459.48,289.23),(470.85,291.1),(475.75,287.34),(472.5,273.4)):
        x=vector(xy); col_base=Point(x).buffer(.37)
        if not int_clip.covers(col_base) or mask.distance(col_base)<.20:continue
        hall_columns.box(x,z,(.616,.616,.122),'stone',axis)
        hall_columns.box(x,z+.122,(.475,.475,underside-z-.122),'cream',axis)
        hall_columns.box(x,underside-.18,(.67,.67,.178),'rib',axis)
        shaft_masks.append(Point(x).buffer(.40))
    if hall_columns.faces:
        project.add(level+'_main_hall_structural_piers',hall_columns,'column',group,source=('CH353-FOOD17',INF),state='photo_estimated',walk='obstacle')
    mask=unary_union([mask,*shaft_masks])
    project.layout.setdefault('standalone_queue_zones',{})[level]=[list(k.exterior.coords) for k in queue_lanes]
    # Dining groups follow the broad central low span and the two unequal exterior wall wings.
    f=Frame2D((463.8,277.8),(0.956,-0.293))
    total=0
    for j in range(-7,8):
        for k in range(-5,8):
            xy=f.at(j*2.20+(j%2)*.13,k*2.35)
            cover=rect(xy,f.u,1.62,1.86)
            if not int_clip.covers(cover) or mask.distance(cover)<.22:
                continue
            total+=dining_set(h,xy,f.u,z,1 if level=='L2' else 0)
    if not h.faces:raise ValueError('No dining furniture')
    project.add(level+'_meal_tables_and_chairs',h,'furniture',group,source=(INT,'CH353-L2-2021',INF),room=room,walk='obstacle')
    project.seats[level+'_public_dining_seats']=total
    for x,y in ((461.7,271.8),(474.8,271.7),(466.9,283.0)):
        c=vector((x,y)); footprint=rect(c,f.u,1.40,.71)
        if int_clip.covers(footprint) and mask.distance(footprint)>.35:
            worktable(item,c,f.u,z,1.30,.62,.875)
            item.box(c,z+.875,(.62,.40,.16),'metal',f.u)
    if item.faces:project.add(level+'_public_cutlery_stations',item,'equipment',group,source=(INT,'CH353-WASH25',INF),room=room,walk='obstacle')
    for j in range(-7,8):
        for k in range(-5,7):
            xy=f.at(j*2.75,k*3.16)
            if int_clip.contains(Point(xy)) and not any(shape.contains(Point(xy)) for shape in prep+service):
                flags.box(xy,z+3.07,(1.38,.116,.061),'fixture',f.u)
                if underside>z+3.14:
                    for side in (-1,1):flags.cylinder(xy+f.u*side*.42,z+3.126,.009,underside-z-3.125,'metal',8)
    project.add(level+'_dining_light_strips',flags,'equipment',group,source=(INT,INF),room=room)
    return service

