"""Floors, facade apertures, true stairs and graded support for 275."""

import math

from metric_geometry import Face, MeshBuffer, Port, orientation
from wenke_program import CENTRAL_CORRIDOR, NORTH_CORRIDOR, SOUTH_CORRIDOR


STRUCTURE = ('WK-CAD', 'WK-OSM', 'WK-ROOF', 'WK-L6-L8')
FAÇADE = ('WK-CAD', 'WK-ROOF')
NORTH = ('WK-CAD', 'WK-ROOF', 'WK-OBLIQUE')
SITE = ('WK-CAD', 'WK-OSM', 'WK-DEM')

ENTRY_SOUTH = (-.40, -21.96)
ENTRY_WEST = (-32.49, -.47)
COURT_W = (-6.08, 2.85)
COURT_E = (4.15, -1.88)


def ring_order(ring, ccw):
    result = [tuple(v) for v in ring]
    if math.dist(result[0], result[-1]) < 1e-6:
        result.pop()
    if (orientation(result) > 0) != ccw:
        result.reverse()
    return result


def add_plate(batch, planar, z0, z1, mat):
    vertices = []
    ids = {}

    def index(v):
        k = tuple(round(c, 7) for c in v)
        if k not in ids:
            ids[k] = len(vertices)
            vertices.append(v)
        return ids[k]

    faces = []
    for tri in planar['triangles']:
        order = tri if orientation(tri) > 0 else tri[::-1]
        faces.append([index((x,y,z1)) for x,y in order])
        faces.append([index((x,y,z0)) for x,y in order[::-1]])
    for plan in planar['rings']:
        for j, ring in enumerate(plan):
            points = ring_order(ring, j == 0)
            for (x, y), (u, v) in zip(points, points[1:] + points[:1]):
                IDs = [index(k) for k in [(x,y,z0), (u,v,z0), (u,v,z1), (x,y,z1)]]
                if len(set(IDs)) == 4:
                    faces.append(IDs)
    batch.add(vertices, faces, mat)


def thin_window(face, port, frame, glass, jamb, lower, two=False):
    a, c, z, h = port.left, port.right, port.bottom, port.head
    m = (a+c)/2.
    glaze_low, glaze_high = .145, .162
    frame_low, frame_high = .09, .20
    side = .047
    if c-a < .80:
        side = .034
    face.band(glass, a+side, c-side, z+.036, h-.031, glaze_low, glaze_high, 'glass_light' if lower else 'glass_mid')
    for s in (a, c-side):
        face.band(frame,s,s+side,z,h,frame_low,frame_high,'frame')
    for height in (z, h-side):
        face.band(frame,a,c,height,height+side,frame_low,frame_high,'frame')
    face.band(frame,m-.021,m+.021,z,h,frame_low,frame_high,'frame')
    if c-a>1.76:
        for t in (a+(c-a)*.25, a+(c-a)*.75):
            face.band(frame,t-.014,t+.014,z,h,frame_low+.02,frame_high,'frame')
    if h-z>1.20:
        face.band(frame,a,c,h-(h-z)*.30-.021,h-(h-z)*.30+.021,frame_low,frame_high,'frame')
    if two:
        face.band(frame,a,c,z+.44,z+.466,frame_low,frame_high,'frame')
    face.band(jamb, a-.117,c+.117,z-.127,z-.038,-.095,.014,'stone_light')
    face.band(jamb, a-.025,c+.025,h+.015,h+.063,-.041,.046,'stone_light')
    face.band(jamb,a-.091,a-.025,z-.026,h+.014,-.028,.018,'stone_light')
    face.band(jamb,c+.025,c+.091,z-.026,h+.014,-.028,.018,'stone_light')


def physical_door(face, port, mesh, canopy=False):
    lo, hi, z, top = port.left, port.right, port.bottom, port.head
    for x in (lo-.044, hi-.011):
        face.band(mesh,x,x+.055,z,top+.061,.06,.22,'frame')
    face.band(mesh,lo-.12,hi+.12,top-.023,top+.118,-.075,.24,'stone_light')
    face.band(mesh,lo+.014,hi-.013,top-.275,top-.053,.145,.167,'glass_mid')
    if canopy:
        for s in (lo-.28,hi+.21):
            face.band(mesh,s,s+.070,z+.02,top+.343,-.52,-.45,'iron')
        face.band(mesh,lo-.425,hi+.427,top+.33,top+.436,-1.01,.16,'stone_light')
        face.band(mesh,lo-.42,hi+.42,top+.421,top+.447,-1.035,-.996,'joint')
    # For walking inspection the two leaves are open along the inside return.
    for s,sign in ((lo+.052,1),(hi-.052,-1)):
        # This narrow edge is just inside the jamb. The full leaf turns in plan.
        if sign > 0:
            a,b = s-.021,s+.031
        else:
            a,b = s-.031,s+.021
        face.band(mesh,a,b,z+.057,top-.302,.24,1.03,'glass_mid')
        face.band(mesh,a-.008,b+.008,z+.027,z+.067,.23,1.07,'frame')
        face.band(mesh,a-.008,b+.008,top-.343,top-.291,.23,1.07,'frame')
        face.band(mesh,a-.009,b+.009,z+.02,top-.298,1.025,1.082,'frame')
        face.line(mesh,[(s,z+.944),(s,z+1.11)],.019,'iron',d=.981)


def local_door(face, point, radius, floor, head):
    du = point[0]-face.center[0]
    dv = point[1]-face.center[1]
    s = du*face.u[0]+dv*face.u[1]
    distance = abs(du*face.n[0]+dv*face.n[1])
    if distance > .245 or s < radius+.15 or s > face.length-radius-.15:
        return None
    return Port(s-radius,s+radius,floor,head)


def eave_strip(face, mesh, low, reach=.72, ribs=True):
    """Shallow tile apron with a real pitched upper face and fascia strip."""
    head=low+.465
    a=[face.p(s,h,d) for s in (.027,face.length-.029)
       for h,d in [(low-.024,-reach),(low+.117,-reach),(head,.087),(low+.039,.092)]]
    mesh.add(a,[(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0),(0,1,2,3),(7,6,5,4)],'tile')
    face.band(mesh,.022,face.length-.023,low,low+.092,-reach-.034,-reach+.013,'stone_light')
    if ribs:
        count=round(face.length/.42)
        for i in range(count-1):
            s=(i+1)*face.length/count
            mesh.tube([face.p(s,low+.12,-reach+.009),face.p(s,head+.003,.078)],.017,'ridge',8)


def window_inset_panels(face, windows, mesh, z,top):
    for p in windows:
        left=max(.09,p.left-.48)
        right=min(face.length-.08,p.right+.48)
        face.band(mesh,left,right,z+.245,p.bottom-.142,-.064,-.004,'plaster')
        face.band(mesh,left,right,p.head+.071,top-.416,-.064,-.004,'plaster')
        face.band(mesh,left,p.left-.106,p.bottom-.142,p.head+.071,-.064,-.002,'plaster')
        face.band(mesh,p.right+.106,right,p.bottom-.142,p.head+.071,-.064,-.002,'plaster')
        face.band(mesh,left,right,z+.351,z+.437,-.088,-.047,'stone_dark')


def floor_shell(builder, frame, tags):
    levels=list(frame['slabs'])
    door_contacts={}
    exterior_windows={level:[] for level in levels}
    for i, level in enumerate(levels):
        data=frame['slabs'][level]
        z=data['elevation_m']
        top=frame['slabs'][levels[i+1]]['elevation_m'] if i+1<len(levels) else frame['roofs_design_z_m']['A8_plate_z_m']
        plate=MeshBuffer()
        add_plate(plate,data['slab'],z-.192,z,'floor_alt')
        builder.emit(f'WK-FLOOR-{level}',f'{level} · 两院结构楼板',plate,'floor',STRUCTURE,'diagram_aligned_display',level,'support')
        builder.records['levels'].append({'id':level,'name':f'{i+1} 层','floor_z_m':z,'state':'inferred','structural_area_m2':data['slab']['area_m2']})
        if i==0:
            for p in (0, 1, 2):
                builder.control(f'WK-FLOOR-{level}',p)
        for j, poly in enumerate(data['outer']['rings']):
            for k, bound in enumerate(poly):
                ring=ring_order(bound,k==0)
                walls, frames, glass, details, doors = (MeshBuffer() for _ in range(5))
                for p, q in zip(ring,ring[1:]+ring[:1]):
                    if math.dist(p,q) < .028:
                        continue
                    f=Face(p,q)
                    outer=k==0
                    north=outer and f.n[1]<-.66 and (p[1]+q[1])*.5>10.0
                    east=outer and f.n[0]<-.52
                    side=f.length
                    portals=[]
                    if i==0:
                        wanted=[('south',ENTRY_SOUTH,2.02),('west',ENTRY_WEST,1.64)] if outer else [('court_w',COURT_W,.78),('court_e',COURT_E,.81)]
                        for key, xy, radius in wanted:
                            op=local_door(f,xy,radius,z,z+(2.68 if outer else 2.43))
                            if op:
                                portals.append(op)
                                midpoint=f.p((op.left+op.right)/2.,z,0)
                                door_contacts[key]=list(midpoint)
                                physical_door(f,op,doors,outer)
                    # Late-1990s teaching facade. Deep window linings, pale
                    # horizontal bands, and broad, uninterrupted masonry piers.
                    start_margin=.46 if side<14.0 else 2.06 if north else 1.28
                    n=max(0,round((side-2*start_margin)/(4.77 if north else 3.89)))
                    if side<2.0:
                        n=0
                    windows=[]
                    masonry_piers=[]
                    if north and side>23. and abs(f.u[0])>.95:
                        masonry_piers=[(x-f.center[0])/f.u[0] for x in (-18.22,17.17)]
                        masonry_piers=[m for m in masonry_piers if 1.52<m<side-1.52]
                    for j0 in range(n):
                        cell=(side-2*start_margin)/n
                        col=start_margin+(j0+.5)*cell
                        span=min(2.64 if north else 2.23,cell*.66)
                        if side<4.2:
                            span*=.83
                        left=col-span/2
                        right=col+span/2
                        if any(not (right < a.left-.36 or left > a.right+.36) for a in portals):
                            continue
                        if any(left<t+1.38 and right>t-1.38 for t in masonry_piers):
                            continue
                        base=z+(1.19 if i==0 and north else .96 if north else .87)
                        head=min(top-.44, z+2.59 if north else z+2.46)
                        if head-base>.67:
                            windows.append(Port(left,right,base,head))
                    for center in masonry_piers:
                        windows.append(Port(center-.382,center+.382,z+1.085,min(z+2.25,top-.54)))
                    walls.merge(f.wall(z-.183,top-.176,.271,portals+windows),lambda x,y,z:(x,y,z))
                    for op in windows:
                        thin_window(f,op,frames,glass,details,i<2,not outer)
                        if outer:
                            exterior_windows[level].append({'a':f.p(op.left,op.bottom),'b':f.p(op.right,op.head),'n':f.n})
                    if north and side>11.6:
                        broad=[w for w in windows if w.right-w.left>1.12]
                        window_inset_panels(f,broad,details,z,top)
                    for center in masonry_piers:
                        span=1.19
                        narrow=next(p for p in windows if abs((p.left+p.right)/2.-center)<1e-6)
                        for a,c in [(center-span,narrow.left-.028),(narrow.right+.028,center+span)]:
                            f.band(details,a,c,z-.174,top-.174,-.243,-.005,'alt')
                        for a,c in [(z-.17,narrow.bottom-.055),(narrow.head+.055,top-.175)]:
                            f.band(details,narrow.left-.033,narrow.right+.033,a,c,-.243,-.004,'alt')
                        for a in (center-span+.017,center+span-.044):
                            f.band(details,a,a+.026,z-.17,top-.176,-.261,-.237,'stone')
                    if side>.40:
                        # Floor fins are physically offset beyond the wall and
                        # sill; the doorway remains an actual aperture.
                        for zz,width,depth,mat in [(top-.286,.138,.106,'stone_light'), (top-.358,.045,.088,'stone'),
                                                   (z+.292,.085,.055,'stone_light')]:
                            if zz<z+.40 and portals:
                                gaps=sorted((x.left-.10,x.right+.10) for x in portals)
                                edges=[0.025]+[a for p0 in gaps for a in p0]+[side-.025]
                                for a,c in zip(edges[::2],edges[1::2]):
                                    f.band(details,a,c,zz,zz+width,-depth,-.004,mat)
                            else:
                                f.band(details,.022,side-.022,zz,zz+width,-depth,-.004,mat)
                        if side>12.0 and outer:
                            for pair in [(.23,.56),(side-.56,side-.23)]:
                                f.band(details,*pair,z-.153,top-.278,-.16,-.003,'brick')
                        if side>17.5 and north:
                            for pair in [(1.08,1.53),(side-1.53,side-1.08)]:
                                f.band(details,*pair,z-.09,top-.31,-.176,-.002,'brick')
                            no_windows=[(1.11,1.5),(side-1.50,side-1.11)]
                            for l,r in no_windows:
                                for row in range(15):
                                    a0=z+.31+row*.202
                                    if a0>=top-.36:
                                        break
                                    f.band(details,l+.013,r-.016,a0,a0+.012,-.185,-.174,'joint')
                        if east and side>3.0:
                            f.band(details,.052,.186,z+.5,top-.22,-.19,.02,'brick')
                        if north and side>20. and level in ('L5','L8'):
                            eave_strip(f,details,top-.28 if level=='L5' else top-.36,.71)
                prefix=f'WK-EXT-{level}-{j}-{k}'
                provenance=NORTH if k==0 else FAÇADE
                for key, buf, role, walk in [('wall',walls,'wall','obstacle'),('reveal',frames,'frame','obstacle'),
                                             ('lights',glass,'glazing','obstacle'),('bands',details,'facade_detail',None),('portal',doors,'door','obstacle')]:
                    if buf.faces:
                        builder.emit(prefix+'-'+key,f'{level} · {"外墙" if k==0 else "内院环墙"} {key}',buf,role,provenance,
                                     'diagram_and_image_derived_display',level,walk)
    if set(door_contacts)!={'west','south','court_e','court_w'}:
        raise ValueError(f'主要外门和两院门没有形成实体开口 {door_contacts}')
    tags['entrance_contacts_local_xyz']=door_contacts
    tags['exterior_windows_by_level']=exterior_windows


def roofs(builder, frame):
    heights=frame['roofs_design_z_m']
    tiers={'A':heights['A_low_plate_z_m'], 'A2':heights['A2_plate_z_m'],
           'A6':heights['A6_plate_z_m'], 'A8':heights['A8_plate_z_m']}
    for key, data in frame['roof_plates'].items():
        z=tiers[key]
        plate, ledge, skirt = MeshBuffer(), MeshBuffer(), MeshBuffer()
        add_plate(plate,data,z-.184,z,'roof')
        # Outline steps always keep the original courtyard and inner edge.
        for footprint in data['rings']:
            for i,bound in enumerate(footprint):
                poly=ring_order(bound,i==0)
                for a,b in zip(poly,poly[1:]+poly[:1]):
                    if math.dist(a,b)<.038:
                        continue
                    f=Face(a,b)
                    high=z+(.67 if key=='A8' else .49)
                    f.band(ledge,0,f.length,z-.11,high,-.027,.142,'mortar')
                    f.band(ledge,0,f.length,high,high+.102,-.085,.188,'stone_light')
                    f.band(skirt,.005,f.length-.005,z-.19,z-.09,-.183,.058,'tile')
                    if f.length>2.7:
                        count=math.ceil(f.length/.275)
                        for j in range(count-1):
                            x=(j+1)*f.length/count
                            f.band(skirt,x-.008,x+.008,z-.197,z-.076,-.191,-.180,'joint')
        for kind, mb in [('surface',plate),('parapet',ledge),('coping',skirt)]:
            if mb.faces:
                builder.emit(f'WK-ROOF-{key}-{kind}',f'{key} · 平屋面、檐口和退台 {kind}',mb,'roof',NORTH,
                             'observed_tier_display_dims_inferred',group='Roof and terraces')
    main=heights['A8_plate_z_m']
    cores=MeshBuffer()
    # The aerial view supports several shallow boxes and elongated low lanterns.
    # Their service functions are a scene arrangement.
    for i,(xmin,ymin,xmax,ymax,h) in enumerate([(-20.9,12.46,-17.28,15.21,1.23),
                                                (15.85,12.36,19.36,15.31,1.36),
                                                (-4.74,11.82,3.45,14.74,1.11),
                                                (-17.25,-17.35,-12.93,-14.73,1.26),
                                                (4.98,-17.63,9.34,-14.61,2.49),
                                                (-4.63,-5.81,-1.97,-.88,.57)]):
        cores.box(xmin,xmax,ymin,ymax,main-.022,main+h,'brick')
        cores.box(xmin-.118,xmax+.118,ymin-.121,ymax+.121,main+h,main+h+.115,'stone_light')
        if i in (0,1,3):
            mid=(ymin+ymax)*.5
            a=[(xmin-.20,ymin-.17,main+h+.05),(xmax+.20,ymin-.17,main+h+.05),
               (xmax+.20,mid,main+h+.52),(xmin-.20,mid,main+h+.52),
               (xmin-.20,ymax+.17,main+h+.05),(xmax+.20,ymax+.17,main+h+.05)]
            cores.add(a,[(0,1,2,3),(3,2,5,4),(0,3,4),(1,5,2),(0,4,5,1)],'tile')
            cores.tube([a[3],a[2]],.072,'ridge',12)
        if i in (2,4,5):
            for n in range(9 if i==2 else 6):
                u=xmin+.24+n*(xmax-xmin-.47)/(9 if i==2 else 6)
                cores.box(u,u+.113,ymin-.045,ymin-.003,main+.28,main+min(h-.15,.88),'joint')
    builder.emit('WK-ROOF-SERVICES','屋面机房、排气窗和檐面',cores,'roof_detail',NORTH,'observed_silhouette_inferred_exact_use',group='Roof and terraces')


def stair_route_and_geometry(builder, frame):
    levels=list(frame['slabs'])
    results=[]
    for label,spec in frame['stairs'].items():
        a,b,c,d=spec['bounds']
        final=b+(d-b)*.50
        x0=a+1.47

        def approach(level,z,y):
            landing_x=a+.74
            if label=='S' and int(level[-1])>=7:
                return [(-16.52,SOUTH_CORRIDOR,z),(-16.52,-12.44,z),(landing_x,-12.44,z),(landing_x,y,z)]
            return [(landing_x,spec['corridor_y'],z),(landing_x,y,z)]

        for index, level in enumerate(levels):
            z=frame['slabs'][level]['elevation_m']
            is_last=index==len(levels)-1
            upper=frame['slabs'][levels[index+1]]['elevation_m'] if not is_last else z+3.44
            landing_x=a+.74
            stairwall=MeshBuffer();treads=MeshBuffer();rail=MeshBuffer();trim=MeshBuffer()
            for p,q,tag in [((a,b),(c,b),'south'),((c,b),(c,d),'east'),((c,d),(a,d),'north'),((a,d),(a,b),'west')]:
                w=Face(p,q)
                aperture=[]
                if tag==spec['opening_side']:
                    s=math.dist(w.center,(landing_x,b if tag=='south' else d))
                    aperture=[Port(s-.56,s+.56,z,z+2.48)]
                    physical_door(w,aperture[0],trim)
                stairwall.merge(w.wall(z-.10,upper-.20,.125,aperture),lambda x,y,z:(x,y,z))
            builder.emit(f'WK-STAIR-{label}-{level}-partition',f'{level} · {label} 楼梯间',stairwall,'stair_enclosure',STRUCTURE,'inferred_display_only',level,'obstacle')
            builder.emit(f'WK-STAIR-{label}-{level}-opening',f'{level} · {label} 梯口门框',trim,'door',STRUCTURE,'inferred_display_only',level,'obstacle')
            lower_y=(b+.30,final-.12)
            higher_y=(final+.12,d-.30)
            y_in=(lower_y[0]+lower_y[1])*.5+(.14 if label=='N' else 0.0)
            y_out=(higher_y[0]+higher_y[1])*.5
            from_corridor=approach(level,z,y_in)
            builder.path(f'JOIN-{label}-{level}',level,from_corridor,.157)
            if is_last:
                continue
            rise=upper-z
            steps=math.ceil(rise/.345)
            step_rise=rise/(2*steps)
            going=.317 if steps>10 else .326
            end=x0+steps*going
            stations=[(landing_x,y_in,z),(x0-.11,y_in,z)]
            for n in range(steps):
                x=x0+n*going
                top=z+(n+1)*step_rise
                treads.box(x,x+going,lower_y[0],lower_y[1],top-.238,top,'stone')
                treads.box(x-.008,x+.020,lower_y[0],lower_y[1],top-.024,top+.002,'stone_light')
                stations.append((x+.48*going,y_in,top))
            mid=z+rise/2
            treads.box(end,end+1.30,lower_y[0],higher_y[1],mid-.25,mid,'stone')
            treads.prism([(x0,z-.315),(end,mid-.320),(end,mid-.086),(x0,z+.016)],0.,lower_y[1]-lower_y[0],
                         'stone',matrix=lambda x,h,t:(x,lower_y[0]+t,h),flip=True)
            stations += [(end+.67,y_in,mid),(end+.67,y_out,mid)]
            for n in range(steps):
                x=end-(n+1)*going
                top=mid+(n+1)*step_rise
                treads.box(x,x+going,higher_y[0],higher_y[1],top-.238,top,'stone')
                treads.box(x+going-.028,x+going+.005,higher_y[0],higher_y[1],top-.026,top+.002,'stone_light')
                stations.append((x+.51*going,y_out,top))
            treads.prism([(x0,upper-.317),(end,mid-.312),(end,mid+.017),(x0,upper-.079)],0.,higher_y[1]-higher_y[0],
                         'stone',matrix=lambda x,h,t:(x,higher_y[0]+t,h),flip=True)
            stations.append((x0-.10,y_out,upper))
            stations.extend(reversed(approach(levels[index+1],upper,y_out)))
            for edge, ybase, is_return in [('left',lower_y[0]+.055,False),('center_a',lower_y[1]-.041,False),
                                           ('center_b',higher_y[0]+.041,True),('right',higher_y[1]-.055,True)]:
                start=z+rise*.5 if is_return else z
                end_z=upper if is_return else mid
                p=(end if is_return else x0,ybase,start+.968)
                q=(x0 if is_return else end,ybase,end_z+.968)
                rail.tube([p,q],.028,'iron',12)
                rail.tube([(p[0],p[1],p[2]-.361),(q[0],q[1],q[2]-.361)],.013,'iron',10)
                for j in range(8):
                    t=j/7
                    x=p[0]+(q[0]-p[0])*t
                    zs=p[2]+(q[2]-p[2])*t
                    rail.tube([(x,ybase,zs-.984),(x,ybase,zs)],.019,'iron',10)
            rail.tube([(end+1.31,lower_y[0]+.022,mid+.96),(end+1.31,higher_y[1]-.022,mid+.96)],.029,'iron',12)
            for y in (lower_y[0]+.049,final,higher_y[1]-.049):
                rail.tube([(end+1.27,y,mid+.015),(end+1.27,y,mid+.98)],.019,'iron',10)
            builder.emit(f'WK-STAIR-{label}-{level}-treads',f'{level} 到 {levels[index+1]} · 两跑、休息台与梯鼻',treads,'stair','WK-CAD WK-L6-L8'.split(),
                         'inferred_display_only',level,'support')
            builder.emit(f'WK-STAIR-{label}-{level}-rails',f'{level} · 连续扶手与栏杆',rail,'rail',STRUCTURE,
                         'inferred_display_only',level,'obstacle')
            builder.path(f'WALK-STAIR-{label}-{level}-{levels[index+1]}',level,stations,.18)
            results.append({'core':label,'lower':level,'upper':levels[index+1],'riser_count':steps*2,
                            'rise_m':step_rise,'going_m':going,'widths_m':[lower_y[1]-lower_y[0],higher_y[1]-higher_y[0]]})
    for level,row in frame['slabs'].items():
        z=row['elevation_m']
        builder.path('SPINE-'+level,level,[(CENTRAL_CORRIDOR,SOUTH_CORRIDOR,z),(CENTRAL_CORRIDOR,NORTH_CORRIDOR,z)],.22)
    return results


def smooth_join_normals(obj, radius=2.10):
    """Keep vertex elevations and soften display normals across small slope breaks."""
    from mathutils import Vector
    from mathutils.kdtree import KDTree

    mesh=obj.data
    mesh.update()
    vertices=[v.co.copy() for v in mesh.vertices]
    normals=[Vector() for v in vertices]
    for polygon in mesh.polygons:
        ids=polygon.vertices
        a,b,c=(vertices[int(i)] for i in ids)
        area_normal=(b-a).cross(c-a)
        if area_normal.z>1e-10:
            for v in ids:
                normals[v]+=area_normal
    points=[Vector((v.x,v.y,0.0)) for v in vertices]
    index=KDTree(len(points))
    for i,p in enumerate(points):
        index.insert(p,i)
    index.balance()
    chosen=[]
    for p in points:
        total=Vector()
        for _,key,distance in index.find_range(p,radius):
            total+=normals[key]*(1.0-distance/radius)**2
        chosen.append(tuple(total.normalized()) if total.length_squared>1e-11 else (0.,0.,1.))
    mesh.normals_split_custom_set_from_vertices(chosen)
    obj['display_normal_filter_radius_m']=radius


def surface(builder, frame, spots):
    s=frame['site']; earth=MeshBuffer()
    style={'site':'site','walk':'walk','road':'stone_light','reference_context':'site'}
    all_faces=[(tri,style[k]) for k,group in s['groups'].items() for tri in group]
    earth.add(s['vertices'],[t for t,_ in all_faces],'site',True)
    earth.colors=[m for _,m in all_faces]
    support_surface=builder.emit('WK-GRADED-SITE','275场地 · 单网格校道、前场和双庭院',earth,'site',SITE,
                                 'display_grading_trial',walk='support',group='Site with courtyards')
    smooth_join_normals(support_surface)
    essential = spots['entrance_contacts_local_xyz']
    south,west = MeshBuffer(),MeshBuffer()
    borders=MeshBuffer()
    sx,sy,floor=essential['south']
    rise=(floor-17.53)/4
    y0=-24.18
    stations=[(sx,y0-.48,17.53)]
    for n in range(4):
        low=y0+n*.34
        h=17.53+(n+1)*rise
        south.box(sx-4.16,sx+4.16,low,low+.34,17.31,h,'stone')
        south.box(sx-4.16,sx+4.16,low-.012,low+.038,h-.026,h+.003,'stone_light')
        stations.append((sx,low+.168,h))
    end=y0+1.36
    south.box(sx-4.16,sx+4.16,end,sy+.082,17.33,floor,'stone')
    for c in (sx-4.28,sx+4.28):
        borders.box(c-.13,c+.13, y0+.04,sy+.06,17.29,floor+.21,'stone')
        borders.box(c-.17,c+.17, y0+.03,sy+.08,floor+.208,floor+.278,'stone_light')
        borders.tube([(c,y0+.29,17.57),(c,end,floor+.92),(c,sy-.10,floor+.92)],.036,'iron',14)
        for y,z in [(y0+.32,17.56),(end-.18,floor+.79),(sy-.16,floor+.914)]:
            borders.tube([(c,y,min(floor+.16,z-.78)),(c,y,z)],.022,'iron',10)
    stations.extend([(sx,end+.16,floor),(sx,sy+.18,floor),(.44,-20.46,floor),(.44,-17.80,floor),(.44,SOUTH_CORRIDOR,floor)])
    builder.path('SOUTH-PUBLIC-ENTRANCE','L1',stations,.25)
    wx,wy,_=essential['west'];toe=-33.79
    west_stations=[(toe-.38,wy,17.635)]
    for n in range(3):
        x=toe+n*.33
        h=17.635+(n+1)*(floor-17.635)/3
        west.box(x,x+.33,wy-2.30,wy+2.30,17.47,h,'stone')
        west.box(x-.012,x+.033,wy-2.30,wy+2.30,h-.025,h+.002,'stone_light')
        west_stations.append((x+.16,wy,h))
    west.box(toe+.99,wx+.18,wy-2.30,wy+2.30,17.47,floor,'stone')
    west_stations.extend([(wx-.08,wy,floor),(wx+.88,wy,floor),(-22.7,wy,floor),(-22.7,SOUTH_CORRIDOR,floor),(sx,SOUTH_CORRIDOR,floor)])
    builder.path('WEST-PUBLIC-ENTRANCE','L1',west_stations,.225)
    builder.emit('WK-SOUTH-STEPS','南入口宽踏步、平台和经际走廊',south,'stairs',SITE,'diagram_location_display_grade','L1','support',group='Site with courtyards')
    builder.emit('WK-WEST-STEPS','西门成组踏步和门槛',west,'stairs',SITE,'diagram_location_display_grade','L1','support',group='Site with courtyards')
    builder.emit('WK-STEP-RETAINS','南阶勒脚、石座与扶手',borders,'site_detail',SITE,'display_grading_trial','L1','obstacle',group='Site with courtyards')

    # An independently editable plinth follows the terrain around all outer
    # and inner walls. It also covers the previously open clearance beneath
    # the horizontal upper slab without raising the surrounding terrain.
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree

    sample=BVHTree.FromPolygons([Vector(p) for p in s['vertices']],[p for p,_ in all_faces],all_triangles=True)
    skirt=MeshBuffer(); stations_count=0
    for j,r in enumerate(frame['slabs']['L1']['outer']['rings'][0]):
        poly=ring_order(r,j==0)
        for a,c in zip(poly,poly[1:]+poly[:1]):
            if math.dist(a,c)<.016:
                continue
            f=Face(a,c)
            parameters=[k*f.length/max(1,math.ceil(f.length/.36)) for k in range(max(1,math.ceil(f.length/.36))+1)]

            def value(t):
                u,v,_=f.p(t,0.,-.038)
                hit=sample.ray_cast(Vector((u,v,21.7)),Vector((0.,0.,-1.)),7.0)[0]
                return (hit.z if hit else floor-.71)-.136

            for t,w in zip(parameters,parameters[1:]):
                zs,zt=value(t),value(w)
                cap=floor-.128
                stations_count+=2
                if min(zs,zt)>cap-.03:
                    continue
                f.prism(skirt,[(t,min(zs,cap-.085)),(w,min(zt,cap-.085)),(w,cap),(t,cap)],-.031,.221,'stone')
    builder.emit('WK-GRADE-PLINTH','独立贴地勒脚 · 外墙与双院',skirt,'foundation',SITE,'display_grading_trial',None,'obstacle',group='Site with courtyards')
    spots['plinth_samples']=stations_count

    # Outdoor court furniture is kept away from thresholds, courtyards use
    # their own park drains and paved ledges without infilling the two holes.
    park=MeshBuffer()
    for x,y,base in [(-15.15,5.51,17.86),(-14.55,-7.68,17.74),(13.31,4.84,17.88),(10.64,-6.78,17.80)]:
        park.box(x-.91,x+.91,y-.26,y+.26,base+.43,base+.51,'stone_light')
        for u in (x-.61,x+.61):
            park.box(u-.14,u+.14,y-.192,y+.192,base-.16,base+.45,'stone')
        park.box(x-.79,x+.79,y-.275,y-.216,base-.006,base+.014,'iron')
    builder.emit('WK-COURT-FIXTURES','庭院坐凳、引水与扶靠部件',park,'site_fixture',FAÇADE,'inferred_display_only','L1','obstacle',group='Site with courtyards')
    slots = [(-10.1,-23.45),(-18.27,17.7),(21.84,17.79),(34.1,-4.98),(-31.95,-4.62)]
    neighbor = MeshBuffer()
    for x,y in slots:
        if y>12.0:
            continue
        z=min(18.08, floor)
        neighbor.box(x-.34,x+.34,y-.30,y+.30,z-.55,z-.468,'stone_dark')
    if neighbor.faces:
        builder.emit('WK-DRAIN-METAL','前场排水格与边桩',neighbor,'site_detail',FAÇADE,'inferred_display_only',group='Site with courtyards')
    builder.records['site_contacts']=[{'id':s0['name'],'xyz':builder.xyz(s0['local_xyz']),
                                      'local_xyz':s0['local_xyz']} for s0 in s['site_controls']]
    builder.records['site_contacts'].append({'id':'WK-SOUTH-SILL','xyz':builder.xyz((sx,sy-.12,floor))})
