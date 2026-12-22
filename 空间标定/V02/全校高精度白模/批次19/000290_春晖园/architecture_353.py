"""353 exterior portals, plates, stairs, roof and independently shaped residence wings."""
import math
import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.geometry.polygon import orient
from shapely.ops import nearest_points, unary_union

from geometry_353 import (Geometry, SITE, DOOR, AERIAL, INF, DORM, SRC, point_xyz, unit, perp, vector,
                          panels, frame, open_leaf, rect, polygons)


class Stair:
    def __init__(self, name, center, angle, w=3.3, depth=6.55):
        self.name=name; self.center=vector(center)
        self.u=np.array([math.cos(math.radians(angle)),math.sin(math.radians(angle))]); self.v=perp(self.u)
        self.width=w; self.depth=depth
        self.footprint=rect(center,self.u,w,depth)
        self.hole=rect(self.xy(0,.33),self.u,w-.27,4.77)

    def xy(self,x,y):
        return self.center+self.u*x+self.v*y

    def run(self, project, level, upper, group, room):
        first,last=project.levels[level],project.levels[upper]
        rise=last-first; n=math.ceil(rise/(2*.185)); r=rise/(2*n)
        start=-2.055; end=1.22; run=(end-start)/n
        landend=2.63; middle=first+rise*.5
        g=Geometry(); rail=Geometry(); lane=1.36; x=.77
        points=[point_xyz(self.xy(-x,-2.40),first)]
        for j in range(n):
            t=start+(j+.5)*run; z=first+(j+1)*r
            g.box(self.xy(-x,t),z-(.20+r),(lane,run+.002,.20+r),'stair',self.u)
            points.append(point_xyz(self.xy(-x,t),z))
        g.box(self.xy(0,(landend+end)*.5),middle-.23,(lane*2+.18,landend-end,.23),'stair',self.u)
        points.extend([point_xyz(self.xy(t,1.82),middle) for t in (-x,0,x)])
        for j in range(n):
            t=end-(j+.5)*run; z=middle+(j+1)*r
            g.box(self.xy(x,t),z-(.20+r),(lane,run+.002,.20+r),'stair',self.u)
            points.append(point_xyz(self.xy(x,t),z))
        points.append(point_xyz(self.xy(x,-2.42),last))
        for lateral,lz,hz,begin,finish in ((-.06,first,middle,start,end),(.06,middle,last,end,start)):
            low=point_xyz(self.xy(lateral,begin+.14*(finish-begin)),lz+.85)
            high=point_xyz(self.xy(lateral,begin+.92*(finish-begin)),hz+.88)
            rail.beam3(low,high,.045)
            for a in (.18,.43,.68,.91):
                s=begin+a*(finish-begin); z=lz+a*(hz-lz)
                rail.cylinder(self.xy(lateral,s),z,.021,.88,'metal',12)
        ramp_prefix=f'{level}_{self.name}'
        obj=project.add(ramp_prefix+'_treads',g,'stair',group,walk='support')
        project.add(ramp_prefix+'_handrails',rail,'railing',group,walk='obstacle')
        return points

    def bottom(self):
        return self.xy(-.77,-2.40)

    def top(self):
        return self.xy(.77,-2.42)

    def enclosure(self, project, level, group, height, lift=False):
        z=project.levels[level]; g=Geometry(); frames=Geometry()
        half=self.width*.5; deep=self.depth*.5
        coords=[self.xy(-half,-deep),self.xy(half,-deep),self.xy(half,deep),self.xy(-half,deep)]
        for i,(a,b) in enumerate(zip(coords,coords[1:]+coords[:1])):
            length=np.linalg.norm(b-a)
            cuts=[(length*.5,2.50,0.,2.26)] if i==0 else []
            if i==2 and not lift:
                cuts=[(length*.50,.85,1.25,2.30)]
            if self.name=='west' and i==3:
                cuts=[(length-.73,1.06,0.,2.17)]
            if self.name=='south' and i==1:
                cuts=[(.73,1.06,0.,2.17)]
            panels(a,b,z,height,.16,g,cuts,'cream')
            for at,w,bottom,top in cuts:
                frame(frames,a+unit(b-a)*at,b-a,z+bottom,w,top-bottom,'door' if not bottom else 'window')
        project.add(f'{level}_{self.name}_stair_walls',g,'wall',group,walk='obstacle')
        project.add(f'{level}_{self.name}_door_frames',frames,'door',group,walk='obstacle')


def level_group(level):
    suffix='Canteen' if level in ('L1','L2') else 'Residence'
    return f'{int(level[1:]):02d}_{suffix}'


def edge_portal(poly, target, width):
    ring=orient(poly).exterior
    hits=[]
    for idx,(a,b) in enumerate(zip(ring.coords, list(ring.coords)[1:])):
        a,b=vector(a),vector(b); length=np.linalg.norm(b-a)
        if length<width+.38:continue
        u=unit(b-a); mid=np.clip(np.dot(vector(target)-a,u),width/2+.18,length-width/2-.18)
        p=a+u*mid
        hits.append((np.linalg.norm(p-target),idx,float(mid),p,u))
    _,idx,mid,point,u=min(hits,key=lambda r:r[0]); inside=perp(u)
    return {'edge':idx,'mid':mid,'xy':point,'u':u,'in':inside,'width':width}


def portal_entry(portal, offset):
    return portal['xy']+portal['in']*offset


def add_lower_shell(project, ports, stairs):
    poly=orient(project.forms['skirt_wall']); outline=list(poly.exterior.coords)
    neighbour=project.forms['357_low_context']
    z_roof=project.sketch['roof']['court_deck_z_m']
    for level in ('L1','L2'):
        z=project.levels[level]
        ceiling=(project.levels['L2'] if level=='L1' else z_roof)-.22
        g=Geometry(); openings=Geometry(); band=Geometry(); drip=Geometry(); vents=Geometry(); thresholds=Geometry()
        for idx,(a,b) in enumerate(zip(outline,outline[1:])):
            a,b=vector(a),vector(b); length=np.linalg.norm(b-a)
            if length<.018:continue
            u=unit(b-a); outside=-perp(u)
            finish='wall'; h=ceiling-z
            slot=[(v['mid'],v['width'],0,2.52 if k=='public' else 2.23,k) for k,v in ports.items() if v['edge']==idx and (level=='L1' or k in ('public','east'))]
            center=(a+b)*.5; adjoining=neighbour.distance(Point(center))<.16
            if adjoining:
                finish='rib'
            elif length>1.65:
                nw=(center[1]>288 and center[0]<476); south=(center[1]<277); east=(center[0]>482 and 265<center[1]<293)
                bay=2.25 if (south or east) else 2.55
                count=max(1,round(length/bay))
                for j in range(count):
                    m=(j+.5)*length/count; wide=min(length/count-.34,1.72 if (south or east) else 1.45)
                    if wide<=.54 or any(abs(m-door[0])<(wide+door[1])*.5+.20 for door in slot):continue
                    if (center[0]<440 and center[1]<286) or (nw and level=='L1' and j%2):
                        base,top=.98,2.33
                    else:
                        base,top=(.55,2.73) if south or east else (.90,2.50)
                    slot.append((m,wide,base,top,'window'))
            seam=perp(u)*.205 if adjoining else np.zeros(2)
            panels(a+seam,b+seam,z,h,.28,g,[t[:4] for t in slot],finish)
            for mid,width,low,high,label in slot:
                p=a+u*mid+.046*outside
                kind='window' if label=='window' else 'door'
                frame(openings,p,u,z+low,width,high-low,kind,sections=3 if ((center[1]<276 or center[0]>483) and kind=='window') else 2)
                if kind=='window':
                    openings.between(p-u*width*.52+outside*.09,p+u*width*.52+outside*.09,z+low-.055,.24,.060,'cream')
                elif level=='L1':
                    thresholds.box(p-outside*.052,z-.146,(width+.08,.46,.146),'stone',u)
                    half=2 if label.startswith('public') or label=='east' else 1
                    if half==2:
                        for k in (-1,1):
                            pc=p+u*k*width*.25
                            open_leaf(openings,pc,u,z,.5*width,2.36,side=k,opening_side=1,glazed=True)
                    else:
                        open_leaf(openings,p,u,z,width,2.14,opening_side=-1,glazed=False)
                    project.opening(None,f'{level}_{label}_portal',p,u,width-.08,z,kind=label,inward=perp(u).tolist())
            if not adjoining:
                band.between(a+outside*.075,b+outside*.075,ceiling-.03,.25,.16,'rib')
                if not any(x[4]!='window' for x in slot):
                    drip.between(a+outside*.09,b+outside*.09,z+.10,.24,.22,'stone')
                if center[1]>298 and length>3.2:
                    for j in range(4): vents.between(center+u*(-.42)+outside*.154,center+u*(.42)+outside*.154,z+2.73+j*.078,.035,.014,'dark')
        group=level_group(level)
        wall=project.add(level+'_separate_canteen_shell',g,'wall',group,source=(SITE,DOOR,INF),state='photo_estimated',walk='obstacle')
        if level=='L1':project.anchor(wall,g,0)
        project.add(level+'_outer_opening_frames',openings,'window',group,source=(SITE,DOOR,INF),walk='obstacle')
        project.add(level+'_external_spandrel_band',band,'trim',group,source=(SITE,DOOR,INF),walk='obstacle')
        project.add(level+'_stone_wall_base',drip,'plinth',group,source=(DOOR,INF),walk='obstacle')
        if thresholds.faces:project.add(level+'_exterior_threshold_sills',thresholds,'floor',group,source=(SITE,DOOR,INF),walk='support')
        if vents.faces:project.add(level+'_rear_service_louvers',vents,'equipment',group,source=(SITE,INF))


def level_plates(project, stairs, z_site):
    poly=project.forms['skirt_wall']; ring=project.forms['high_ring']; lowroof=Polygon(ring.interiors[0])
    base=Geometry(); base.prism(poly,10.28,12.30,'stone')
    project.add('L1_conforming_foundation_plinth',base,'foundation','Site_353',walk='obstacle')
    ids=list(project.levels)
    for j,level in enumerate(ids):
        z=project.levels[level]; floor=poly if j<2 else ring
        if level=='L2':floor=floor.difference(unary_union([s.hole for s in stairs]))
        if j>=2:floor=floor.difference(unary_union([s.hole for s in stairs if s.name!='canteen']))
        g=Geometry(); g.prism(floor,z-.22,z,'floor')
        ob=project.add(level+'_structural_floor',g,'floor',level_group(level),source=(SITE,INF),walk='support')
        if level in ('L3','L9'):project.anchor(ob,g,len(g.vertices)//2)
    roof=project.sketch['roof']; g=Geometry()
    g.prism(lowroof,roof['court_deck_z_m']-.28,roof['court_deck_z_m'],'court')
    low_edges=poly.difference(Polygon(ring.exterior))
    g.prism(low_edges,roof['court_deck_z_m']-.29,roof['court_deck_z_m'],'cream')
    project.add('L2_central_low_roof',g,'roof','Roof_Low_Court',source=(SITE,AERIAL,INF),walk='support')
    coping=Geometry(); coping.prism(lowroof.difference(lowroof.buffer(-.16,join_style='mitre')),roof['court_deck_z_m'],roof['court_deck_z_m']+.33,'roof')
    project.add('L2_low_roof_coping',coping,'trim','Roof_Low_Court',source=(SITE,AERIAL,INF),walk='obstacle')
    return lowroof


def ring_raycast(boundary, center, angle):
    vec=np.array([math.cos(angle),math.sin(angle)])
    hits=LineString([center,center+vec*200]).intersection(boundary)
    candidates=list(hits.geoms) if hasattr(hits,'geoms') else [hits]
    points=[vector(o.coords[0]) for o in candidates if o.geom_type=='Point' and not o.is_empty]
    return min(points,key=lambda p:np.linalg.norm(p-center))


def residence_slices(project, court, stairs, connector_shapes):
    ring=project.forms['high_ring']; outer=ring.exterior
    court_edge=court.buffer(1.66,join_style='mitre').exterior
    center=vector(court.centroid.coords[0]); nodes=project.cad([[723,1170],[502,1332],[753,1436]])
    angles=np.unwrap(np.array([math.atan2(p[1]-center[1],p[0]-center[0]) for p in nodes]),period=2*math.pi)
    if any(np.diff(angles)<0):
        angles=np.sort(np.mod(angles,2*math.pi))
    if len(angles)!=3:raise ValueError(angles)
    limits=[(*s,) for s in zip(angles.tolist(), angles[1:].tolist()+[angles[0]+2*math.pi])]
    free=ring.difference(unary_union([stair.footprint.buffer(.20) for stair in stairs]+connector_shapes))
    result=[]; gap_fractions=[(.07,.16),(.08,.11),(.075,.09)]
    for wing,(theta0,theta1),n,gap in zip(('NW','SW','E'),limits,(6,8,10),gap_fractions):
        launch=theta0+(theta1-theta0)*gap[0]; finish=theta1-(theta1-theta0)*gap[1]
        f=np.linspace(launch,finish,n+1)
        for j,(t0,t1) in enumerate(zip(f,f[1:]),1):
            a,b=(ring_raycast(outer,center,t) for t in (t0,t1))
            front_a,front_b=(ring_raycast(court_edge,center,t) for t in (t0,t1))
            back_a=a+unit(front_a-a)*.98; back_b=b+unit(front_b-b)*.98
            raw=Polygon([front_a,front_b,back_b,back_a])
            if not raw.is_valid or raw.area<12.7 or raw.intersection(free).area<raw.area*.93:
                continue
            length=[np.linalg.norm(front_a-front_b),np.linalg.norm(back_a-back_b)]
            depth=float(np.linalg.norm((back_a+back_b-front_a-front_b)*.5))
            if min(length)<1.88 or depth<3.17:continue
            result.append({'wing':wing,'slot':j,'front':[front_a,front_b],'back':[back_a,back_b],
                           'edge':[a,b],'polygon':raw,'depth':depth,'min_width':float(min(length))})
    return result


def courtyard_run(court, a, b):
    edge=court.buffer(.88,join_style='mitre').exterior
    na=edge.project(Point(a)); nb=edge.project(Point(b)); length=edge.length
    if (nb-na)%length <= (na-nb)%length:
        forward=True; span=(nb-na)%length
    else:
        forward=False; span=(na-nb)%length
    # Include each actual corner so a chord cannot cut an open atrium.
    walks=[(0.,vector(edge.interpolate(na).coords[0]))]
    for p in edge.coords[:-1]:
        d=edge.project(Point(p)); d=((d-na) if forward else (na-d))%length
        if .000001<d<span-.000001:walks.append((d,vector(p)))
    walks.append((span,vector(edge.interpolate(nb).coords[0])))
    return [p for _,p in sorted(walks,key=lambda item:item[0])]


def lift_well(project, stair, level, core_room, footprint_candidates):
    z=project.levels[level]; top=z+(project.levels.get(f'L{int(level[1:])+1}',project.sketch['roof']['high_slab_z_m'])-z)-.20
    ring=project.forms['high_ring'] if level not in ('L1','L2') else project.forms['skirt_wall']
    targets=[stair.xy(s*2.83,t) for s,t in footprint_candidates]
    viable=[target for target in targets if ring.covers(rect(target,stair.u,1.95,2.02).buffer(.06))]
    p=viable[0] if viable else None
    if p is None:return
    g=Geometry(); structural=Geometry()
    for side in (-1,1):
        structural.box(p+stair.u*side*.92,z,(.19,2.02,top-z),'cream',stair.u)
    structural.box(p+stair.v*.92,z,(1.85,.18,top-z),'cream',stair.u)
    structural.box(p-stair.v*.93,z+2.12,(1.83,.16,max(.22,top-z-2.12)),'cream',stair.u)
    g.box(p-stair.v*.90,z+.04,(1.33,.075,2.07),'metal',stair.u)
    g.box(p-stair.v*.944,z+.04,(.024,.009,2.07),'dark',stair.u)
    g.box(p+stair.u*.84-stair.v*.98,z+1.01,(.075,.045,.20),'frame',stair.u)
    g.box(p+stair.u*.84-stair.v*.99,z+1.08,(.040,.024,.044),'fixture',stair.u)
    group=level_group(level)
    project.add(f'{level}_{stair.name}_lift_shaft',structural,'wall',group,source=(SITE,'CH353-LIFT21',INF),walk='obstacle')
    project.add(f'{level}_{stair.name}_lift_landing',g,'equipment',group,source=('CH353-LIFT21',DORM,INF),room=core_room,walk='obstacle')


def court_balustrade(project,court,level,h=.99):
    z=project.levels[level]; g=Geometry(); base=Geometry()
    for a,b in zip(court.exterior.coords,list(court.exterior.coords)[1:]):
        a,b=vector(a),vector(b); length=float(np.linalg.norm(b-a)); u=unit(b-a)
        base.between(a,b,z,.18,.29,'cream')
        g.between(a,b,z+h,.065,.075,'metal')
        g.between(a,b,z+.40,.055,.056,'metal')
        count=max(2,math.ceil(length/.95))
        for j in range(count):
            p=a+u*length*(j+.5)/count;g.cylinder(p,z+.28,.020,h-.23,'metal',10)
    group=level_group(level)
    project.add(level+'_inner_court_base',base,'trim',group,source=(SITE,AERIAL),state='photo_estimated',walk='obstacle')
    project.add(level+'_inner_gallery_railing',g,'railing',group,source=(AERIAL,INF),state='photo_estimated',walk='obstacle')


def upper_room_shells(project, court, slices, level):
    z=project.levels[level]; group=level_group(level)
    roof=project.sketch['roof']['high_slab_z_m']; nxt=project.levels.get(f'L{int(level[1:])+1}',roof); h=nxt-z-.22
    structure=Geometry(); cornice=Geometry(); slots=Geometry(); rail=Geometry()
    external=orient(project.forms['high_ring']).exterior
    neighbour=project.forms['357_low_context']
    room_entries={}
    for bay in slices:
        item=f"{level}-{bay['wing']}-{bay['slot']:02d}"
        room=project.room(item,level,f"{bay['wing']} 翼 {bay['slot']:02} 双人间",'dormitory',source=(DORM,AERIAL,INF),area=bay['polygon'].area)
        a,b=bay['front']; c,d=bay['back']; e,f=bay['edge']
        # Leave the outer gallery face clear and form the window/door in its roomward wall.
        along=unit(b-a); frontlen=float(np.linalg.norm(b-a)); doorw=.92 if frontlen>2.29 else .85
        md=frontlen*.51; inward=unit((c+d-a-b)*.5)
        panels(a,b,z,h,.125,structure,[(md,doorw,0,2.08)],'wall')
        gate=a+along*md
        frame(slots,gate,along,z,doorw,2.08,'door',depth=.10)
        hinge=1 if bay['wing']=='NW' and bay['slot'] in (4,6) else -1
        open_leaf(slots,gate,along,z,doorw,2.06,side=hinge,opening_side=1 if np.dot(perp(along),inward)>0 else -1)
        project.opening(room,f'{item}_door',gate,along,doorw-.08,z,kind='residence',inward=inward.tolist())
        room_entries[room]={'gateway':gate,'in':inward,'span':doorw}
        for p,q in ((a,c),(b,d)):
            # Each shared partition is created only on its first adjacent face.
            key=tuple(sorted((tuple(np.round(p,4)),tuple(np.round(q,4)))))
            if key not in panel_seen:
                panel_seen.add(key);structure.between(p,q,z,.13,h,'wall')
        distance=float(np.linalg.norm(c-d)); u=unit(d-c)
        units=2 if distance>3.15 else 1
        use_width=max(.94,min(distance/units-.35,2.28))
        cuts=[(distance*(j+.5)/units,use_width,.42,2.38) for j in range(units)]
        panels(c,d,z,h,.18,structure,cuts,'cream')
        for at,width,low,top in cuts:
            p=c+u*at
            frame(slots,p,u,z+low,width,top-low,'window',sections=2 if units==2 else 3)
            slots.between(p-u*width*.53,p+u*width*.53,z+.36,.28,.063,'stone')
        if units>1:
            balcony=(e+f)*.5; inside=(c+d)*.5; axis=unit(inside-balcony)
            structure.box(balcony+axis*.09,z-.20,(.19,.26,h+.2),'rib',perp(axis))
        # A real projecting slab edge screens the room window behind a shallow balcony.
        rail.between(e,f,z+.03,.16,.44,'rib')
        rail.between(e,f,z+.94,.054,.064,'metal')
        eu=unit(f-e); span=float(np.linalg.norm(f-e))
        for k in range(max(2,math.ceil(span/.56))):
            n=max(2,math.ceil(span/.56)); rail.cylinder(e+eu*span*(k+.5)/n,z+.43,.018,.51,'metal',9)
        for edge,inside in ((e,c),(f,d)):
            key=tuple(np.round(edge,4));
            if key in rib_seen:continue
            rib_seen.add(key);direction=unit(inside-edge)
            structure.box(edge+direction*.095,z-.22,(.37,.32,h+.22),'rib',perp(direction))
            structure.between(edge+direction*.14,inside,z,.12,h,'cream')
    covered=unary_union([LineString(bay['edge']).buffer(.75) for bay in slices])
    for a,b in zip(external.coords,list(external.coords)[1:]):
        a,b=vector(a),vector(b)
        if np.linalg.norm(b-a)<.025:continue
        normal=perp(unit(b-a)); near=neighbour.distance(Point((a+b)*.5))<.14
        if near:
            infill=normal*.205
            cornice.between(a+infill,b+infill,nxt-.26,.31,.29,'rib')
            structure.between(a+infill,b+infill,z,.23,h,'wall')
            continue
        cornice.between(a,b,nxt-.26,.31,.29,'rib')
        unfilled=LineString([a,b]).difference(covered)
        for frag in list(unfilled.geoms) if hasattr(unfilled,'geoms') else [unfilled]:
            if frag.geom_type!='LineString' or frag.length<.22:continue
            p,q=map(vector,(frag.coords[0],frag.coords[-1])); l=frag.length
            if l>2.05:
                slot=[(l*.5,min(l-.36,.92),1.11,2.33)]
                panels(p,q,z,h,.23,structure,slot,'wall')
                frame(slots,(p+q)*.5,q-p,z+1.11,slot[0][1],1.22,'window',sections=1)
            else:
                structure.between(p,q,z,.21,h,'wall')
    wall=project.add(level+'_three_wing_walls_and_balcony_piers',structure,'wall',group,source=(SITE,AERIAL,DORM,INF),state='photo_estimated',walk='obstacle')
    if level=='L6':project.anchor(wall,structure,len(structure.vertices)//2)
    project.add(level+'_independent_window_door_frames',slots,'window',group,source=(AERIAL,DORM,INF),walk='obstacle')
    project.add(level+'_continuous_slab_cornice',cornice,'trim',group,source=(AERIAL,SITE),state='photo_estimated',walk='obstacle')
    project.add(level+'_exterior_balcony_rails',rail,'railing',group,source=(AERIAL,DORM,INF),walk='obstacle')
    court_balustrade(project,court,level)
    return room_entries


def residence_shell_and_furnishing(project, court, stairs, connectors, furnish):
    entries={}; slice_shapes=residence_slices(project,court,stairs,connectors)
    for k in range(3,10):
        level=f'L{k}'; panel_seen.clear(); rib_seen.clear()
        entries.update(upper_room_shells(project,court,slice_shapes,level))
        for bay in slice_shapes:
            identifier=f"{level}-{bay['wing']}-{bay['slot']:02d}"
            furnish(project,level,identifier,bay,entries[identifier])
    project.layout['residence_room_count_by_wing']={w:sum(b['wing']==w for b in slice_shapes) for w in ('NW','SW','E')}
    project.layout['court_walk_clearance_m']=1.66
    return entries


panel_seen=set()
rib_seen=set()


def high_roof(project, stairs):
    ring=project.forms['high_ring']; z=project.sketch['roof']['high_slab_z_m']; group='Roof_High_353'
    roofs=Geometry(); roofs.prism(ring,z-.24,z,'roof')
    ob=project.add('R353_three_curved_high_roof_segments',roofs,'roof',group,source=(SITE,AERIAL),state='photo_estimated',walk='support')
    project.anchor(ob,roofs,0)
    outer=Polygon(ring.exterior); inner=Polygon(ring.interiors[0]); shapes=outer.difference(outer.buffer(-.19,join_style='mitre')).union(inner.buffer(.16,join_style='mitre').difference(inner))
    lip=Geometry(); cap=Geometry();
    lip.prism(shapes,z,z+.76,'wall'); cap.prism(shapes.buffer(.042).intersection(ring.buffer(.045)).difference(project.forms['357_low_context'].buffer(.015)),z+.76,z+.83,'cream')
    project.add('R353_high_parapet_wall',lip,'wall',group,source=(AERIAL,SITE,INF),walk='obstacle')
    project.add('R353_parapet_caps',cap,'trim',group,source=(AERIAL,SITE),state='photo_estimated',walk='obstacle')
    equipment=Geometry(); blocks=Geometry(); masts=Geometry()
    for stair in stairs:
        if stair.name=='canteen':continue
        cy=stair.xy(0,-.15); u=stair.u
        for sign in (-1,1):
            blocks.box(cy+u*sign*1.56,z,(.16,3.40,1.61),'cream',u)
            blocks.box(cy+stair.v*sign*1.61,z,(3.08,.16,1.61),'wall',u)
        blocks.box(cy,z+1.61,(3.43,3.64,.16),'cream',u)
        masts.cylinder(cy+stair.v*1.02,z+1.77,.035,.30,'metal',12)
    for pp in ((451.6,289.4),(470.2,267.9),(477.7,273.7),(480.1,291.9)):
        if ring.contains(Point(pp).buffer(.85)):
            equipment.box(pp,z,(1.65,1.35,.19),'stone');equipment.cylinder(pp,z+.19,.55,.94,'metal',24)
            equipment.cylinder(pp,z+1.13,.55,.090,'metal',24,top_radius=.44)
            equipment.cylinder(pp,z+1.22,.10,.12,'dark',14)
    project.add('R353_vertical_core_upstands',blocks,'wall',group,source=(AERIAL,'CH353-LIFT21',INF),walk='obstacle')
    project.add('R353_roof_tanks_and_bases',equipment,'equipment',group,source=(AERIAL,'CH353-SAT-ROOF',INF),walk='obstacle')
    project.add('R353_service_vents',masts,'equipment',group,source=(AERIAL,INF))
