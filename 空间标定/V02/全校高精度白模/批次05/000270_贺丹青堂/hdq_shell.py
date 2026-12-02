"""Photo-led modern masonry, true openings, curved glazing, entry hardware and flat roofs."""
from __future__ import annotations
import math

from hdq_dimensions import L1, LEVELS, ROOFS, SITE_Y
from metric_geometry import Face, MeshBuffer, Port

PLAN=('HDQ-04','HDQ-05')
IMAGES=('HDQ-04','HDQ-06','HDQ-07')


def slab(buffer, faces, z0, z1, material):
    for triangle in faces:
        buffer.prism(triangle,z0,z1,material)


def panel_tiles(face,data,z0,z1,openings,spacing=.188,h_spacing=.178):
    # Individual pale cladding pieces occupy a thin closed layer outside the structural wall.
    for row in range(math.ceil((z1-z0)/h_spacing)):
        a=z0+row*h_spacing+.0032
        b=min(z1-.0032,a+h_spacing-.007)
        if b-a<.033:continue
        for col in range(math.ceil(face.length/spacing)):
            u=col*spacing+.003
            v=min(face.length-.003,u+spacing-.007)
            if v-u<.035:continue
            for door in openings:
                if u<door.right+.008 and v>door.left-.008 and a<door.head+.007 and b>door.bottom-.009:
                    break
            else:
                material=('brick' if (row+3*col)%17 else 'alt')
                face.band(data,u,v,a,b,-.0148,-.002,material)


def frame(face,ap,hull,glaze,columns=2,rows=2,hood=True):
    l,r,z0,z1=ap.left,ap.right,ap.bottom,ap.head
    w=r-l
    for s in (l+.023,r-.023):
        face.band(hull,s-.026,s+.026,z0-.006,z1+.004,.021,.113,'frame')
        face.band(hull,s-.035,s+.036,z0+.003,z1-.002,.093,.135,'post')
    for z in (z0+.018,z1-.024):
        face.band(hull,l+.016,r-.018,z-.026,z+.021,.025,.127,'frame')
    for i in range(1,columns):
        s=l+w*i/columns
        face.band(hull,s-.019,s+.017,z0+.014,z1-.010,.032,.139,'frame')
    for k in range(1,rows):
        z=z0+(z1-z0)*k/rows
        face.band(hull,l+.017,r-.019,z-.020,z+.023,.034,.134,'frame')
    face.band(glaze,l+.037,r-.035,z0+.036,z1-.044,.135,.153,'glass_mid')
    face.band(hull,l-.073,r+.073,z0-.058,z0-.013,-.132,.235,'stone_light')
    face.band(hull,l-.048,r+.048,z0-.082,z0-.061,-.098,.108,'ridge')
    if hood:
        face.band(hull,l-.100,r+.100,z1+.046,z1+.148,-.233,.035,'lining')
        face.band(hull,l-.086,r+.087,z1+.022,z1+.048,-.154,.020,'stone_light')


def ventilation(face,at,level):
    m=MeshBuffer()
    fz=level+.378
    for s in (at-.241,at+.242):
        m.tube([face.p(s,fz+.301,.05),face.p(s,fz-.085,-.394),face.p(s,fz-.083,-.062)],.017,'iron',8)
    face.band(m,at-.380,at+.379,fz,fz+.436,-.389,-.07,'lining')
    face.band(m,at-.336,at+.335,fz+.048,fz+.368,-.409,-.389,'post')
    for j in range(9):
        z=fz+.071+.0315*j
        face.band(m,at-.322,at+.319,z,z+.012,-.421,-.407,'stone_dark')
    for y in (at-.09,at+.091):
        face.line(m,[(y,fz+.237),(y+.021,fz+.323),(y+.021,fz+.460)],.014,'iron',-.466,8)
    return m


def direction(face):
    nx,ny=face.n
    if abs(nx)>abs(ny):return 'east' if nx<0 else 'west'
    return 'south' if ny>0 else 'north'


def face_coords(face,u,v):
    du=u-face.center[0];dv=v-face.center[1]
    return du*face.u[0]+dv*face.u[1]


def is_arc(a,b,arcs):
    def trace(q):return min(math.hypot(q[0]-s[0],q[1]-s[1]) for s in arcs)<1e-4
    return trace(a) and trace(b)


def preview_sign(builder,face,shape):
    center=face_coords(face,10.91,-13.21)
    zcenter=20.71
    # Lettering is photo derived. The panel and letters remain individually editable.
    width,height=3.63,.81
    par=MeshBuffer()
    face.band(par,center-width/2-.036,center+width/2+.036,zcenter-height/2-.028,zcenter+height/2+.027,-.093,-.005,'post')
    for s in (center-width/2-.043,center+width/2+.039):
        face.band(par,s-.014,s+.014,zcenter-height/2-.029,zcenter+height/2+.028,-.111,-.083,'stone_dark')
    for z in (zcenter-height/2-.029,zcenter+height/2+.027):
        face.band(par,center-width/2,center+width/2,z-.018,z+.013,-.110,-.087,'frame')
    face.band(par,center-.009,center+.009,zcenter-height*.48,zcenter+height*.49,-.100,-.092,'iron')
    builder.emit('ENTRY-SIGN-PLATE','原实拍匾位置、两块石板与拼缝',par,'sign',('HDQ-06','HDQ-08'),'photo_estimated','L1',group='东入口匾额')
    points=[]
    for glyph in shape:
        m=MeshBuffer()
        def co(xy,d):
            u,v=xy
            return face.p(center+(u-.50)*width,zcenter+(v-.5)*height,d)
        for vs in glyph['triangles']:
            m.add([co(q,-.113) for q in vs],[(0,1,2)],'ivory')
        for edge in glyph['edges']:
            for a,b in zip(edge,edge[1:]):
                m.add([co(a,-.113),co(b,-.113),co(b,-.091),co(a,-.091)],[(0,1,2,3)],'stone_light')
        key='ENTRY-CHAR-'+glyph['letter']
        builder.emit(key,'金庸题字实拍轮廓 '+glyph['letter'],m,'inscription',('HDQ-06','HDQ-08'),'photo_estimated','L1',group='东入口匾额')
        points.append({'component':key,'starter':co(glyph['test_uv'],-.33),'direction':face.n,'display_relief_depth_m':.020})
    return points


def main_entry(builder,face,port,site):
    m=MeshBuffer()
    low,high=port.left,port.right
    x=(low+high)*.5
    # The glazed lateral packets remain fixed. Central pair opens into the same foyer floor.
    for s in (low+.034,low+.816,high-.798,high-.039):
        face.band(m,s-.035,s+.035,L1+.017,port.head+.010,.011,.169,'frame')
    for z in (port.head-.037,L1+2.512):
        face.band(m,low+.007,high-.009,z-.030,z+.037,.007,.158,'frame')
    for a,b in ((low+.036,low+.785),(high-.766,high-.048)):
        face.band(m,a,b,L1+.064,L1+2.486,.045,.075,'glass_mid')
    face.band(m,low+.030,high-.034,L1+2.55,port.head-.064,.039,.068,'glass_mid')
    # Full-depth doors with true rail, glazing, metal handles and hinge return.
    for side,s0 in ((1,x-.736),(-1,x+.735)):
        start=face.p(s0,L1,.158)
        direction=(face.n[0],face.n[1]);span=(side*face.u[0],side*face.u[1])
        def pose(a,b,z):return(start[0]+a*direction[0]+b*span[0],start[1]+a*direction[1]+b*span[1],z)
        for t in (.029,1.23):
            m.box(t-.026,t+.023,-.027,.031,L1+.023,L1+2.456,'post',matrix=pose)
        for z in (L1+.049,L1+1.238,L1+2.432):
            m.box(.009,1.251,-.029,.034,z-.025,z+.028,'frame',matrix=pose)
        m.box(.051,1.199,-.011,.011,L1+.079,L1+2.401,'glass_mid',matrix=pose)
        m.tube([pose(1.107,.041,L1+.968),pose(1.107,.041,L1+1.367)],.016,'stone_light',12)
        m.tube([pose(.761,.029,L1+1.038),pose(1.027,.029,L1+1.038)],.016,'frame',12)
    face.band(m,low-.062,high+.064,L1-.074,L1,-.166,.310,'lining')
    builder.emit('ENTRY-GLAZED-PORTAL','双开启门真实扇、侧格、横梁和同平门槛',m,'door',IMAGES,'photo_estimated','L1',
                 'obstacle',group='东入口玻璃与雨篷')
    m=MeshBuffer()
    canopy_z=L1+2.65
    face.band(m,x-2.77,x+2.77,canopy_z-.157,canopy_z,-2.82,.134,'lining')
    face.band(m,x-2.78,x+2.78,canopy_z-.109,canopy_z+.036,-2.89,-2.66,'stone_light')
    for b in (-1,1):
        u=x+b*2.52
        face.band(m,u-.042,u+.043,canopy_z-.161,canopy_z+.041,-2.84,.029,'frame')
        m.tube([face.p(u,canopy_z+.071,-2.35),face.p(u,canopy_z+.486,-1.59),face.p(u,canopy_z+1.268,-.012)],.025,'iron',14)
        for level,depth in ((canopy_z+.048,-2.39),(canopy_z+1.290,-.013)):
            face.band(m,u-.089,u+.086,level-.119,level+.087,depth-.043,depth+.011,'post')
    for s in (x-2.04,x-.76,x+.56,x+1.89):
        face.line(m,[(s,canopy_z-.164),(s+.279,canopy_z-.164)],.043,'light',-1.87,12)
    builder.emit('ENTRY-CANOPY','实拍斜拉雨篷与墙座',m,'canopy',IMAGES,'photo_estimated','L1',group='东入口玻璃与雨篷')
    plaque=MeshBuffer()
    for s,z,w,h in ((x-2.99,L1+1.43,.645,.451),(x-2.94,L1+.89,.58,.391),(x+2.78,L1+1.5,.501,.218),(x+2.9,L1+1.03,.694,.423)):
        face.band(plaque,s-w/2,s+w/2,z-h/2,z+h/2,-.075,-.027,'stone_light')
        for j in range(3):
            y=z-h*.21+j*h*.193
            face.band(plaque,s-w*.37,s+w*(.16+.02*j),y,y+.010,-.085,-.072,'post')
    builder.emit('ENTRY-WALL-PLAQUES','东口所见铭牌位置与浅字划',plaque,'sign',('HDQ-06','HDQ-08'),'photo_estimated','L1',group='东入口匾额')


def exterior(builder, assets):
    info={'window_samples':[],'sign_rays':[], 'entrance_ray':None}
    arcs=assets['shell']['rounded_samples']
    site=assets['site']['entrance']
    order=list(LEVELS)
    for index,level in enumerate(order):
        z=LEVELS[level]
        cap=LEVELS[order[index+1]] if index+1<len(order) else ROOFS['A6_plate']
        ring=assets['shell']['ground'] if level=='L1' else assets['shell']['a6']
        round_bits=MeshBuffer()
        round_glass=MeshBuffer()
        for i,(p,q) in enumerate(zip(ring,ring[1:])):
            face=Face(p,q)
            axis=direction(face)
            key=level+'-'+str(i+1).zfill(2)
            center=face.p(face.length*.5,z,0)
            is_low=level=='L1' and min(p[1],q[1])<-3.0
            roof=ROOFS['A2_low'] if is_low else cap
            curved=is_arc(p,q,arcs)
            is_entry=is_low and axis=='east' and min(p[1],q[1])<SITE_Y<max(p[1],q[1]) and face.length>7.
            apertures=[]
            if is_entry:
                c=face_coords(face,site['entrance_wall_u'],SITE_Y)
                apertures += [Port(c-2.32,c+2.32,L1,L1+3.297),Port(c-1.95,c+1.95,L1+3.465,L1+4.901)]
                for key_v in (-15.,-13.42,-11.93):
                    a=face_coords(face,site['entrance_wall_u'],key_v)
                    if .38<a<face.length-.32:
                        apertures.append(Port(a-.293,a+.301,L1+.61,L1+2.269))
                main_entry(builder,face,apertures[0],site)
                info['sign_rays']=preview_sign(builder,face,assets['signage'])
                info['entrance_ray']={'out':face.p(c,L1+1.42,-.24),'direction':list(face.n),'physical_width_study_m':1.472}
            elif is_low and face.length>8.0:
                count=max(3,int(face.length/4.3))
                for n in range(count):
                    mid=face.length*(n+.5)/count
                    apertures.append(Port(mid-.571,mid+.574,L1+3.74,L1+4.79))
            elif curved and index>0:
                apertures=[Port(0,face.length,z+.66,z+2.493)]
            elif not curved and face.length>2.38:
                count=max(1,round(face.length/3.38))
                stride=face.length/count
                for n in range(count):
                    c=stride*(n+.5)
                    w=min(stride*.593,2.25)
                    bottom=z+(.83 if axis=='north' else .72)
                    top=min(roof-.35,z+2.48)
                    if top-bottom>.51:
                        apertures.append(Port(c-w/2,c+w/2,bottom,top))
            elif not curved and face.length>.81 and index>0 and axis=='east':
                apertures=[Port(face.length*.18,face.length*.82,z+.82,z+2.41)]
            if curved:
                floor=z if index else 15.20
                m=face.wall(floor,roof,.296,apertures)
                panel_tiles(face,m,floor,roof,apertures,spacing=.14,h_spacing=.178)
                round_bits.merge(m,lambda x,y,z:(x,y,z))
                if apertures:
                    ap=apertures[0]
                    face.band(round_bits,0,face.length,ap.bottom-.078,ap.bottom-.008,-.133,.126,'lining')
                    face.band(round_glass,0,face.length,ap.bottom+.041,ap.head-.047,.056,.071,'glass_mid')
                    step=min(range(len(arcs)),key=lambda j:math.dist(p,arcs[j]))
                    if step%3==0:
                        face.band(round_bits,.001,min(.033,face.length*.33),ap.bottom-.004,ap.head+.033,.017,.103,'iron')
                    face.band(round_bits,0,face.length,ap.head+.018,ap.head+.123,-.157,.038,'lining')
                    face.band(round_bits,0,face.length,ap.head-.053,ap.head-.008,.021,.115,'frame')
                    face.band(round_bits,0,face.length,ap.bottom-.015,ap.bottom+.029,.017,.116,'frame')
                    face.band(round_bits,0,face.length,ap.bottom+1.177,ap.bottom+1.222,.021,.119,'frame')
                    info['window_samples'].append({'cell':key,'body':'CURVED-FACADE-'+level,'point':face.p(face.length*.49,ap.bottom+.58,-.185),'direction':list(face.n),'is_curved':True})
                continue
            status='photo_estimated' if axis in ('east','south') else 'inferred'
            floor=z if index else 15.20
            body=face.wall(floor,roof,.294,apertures)
            panel_tiles(face,body,floor,roof,apertures)
            if not is_entry:
                face.band(body,0.,face.length,roof-.082,roof-.014,-.047,.009,'lining')
            builder.emit('WALL-'+key,'白方砖墙及洞口 '+axis+' '+key,body,'wall',IMAGES,status,level,'obstacle',group='立面围护')
            m=MeshBuffer();g=MeshBuffer()
            for j,ap in enumerate(apertures):
                if is_entry and j==0:
                    continue
                frame(face,ap,m,g,columns=4 if is_entry and j==1 else 2 if ap.right-ap.left>1.0 else 1,
                      rows=3 if is_entry and j==1 else 2,hood=not is_low and j%2==0 and not is_entry)
                info['window_samples'].append({'cell':key+'-'+str(j+1),'body':'WALL-'+key,'point':face.p((ap.left+ap.right)/2,ap.bottom+.382*(ap.head-ap.bottom),-.188),
                                               'direction':list(face.n),'is_curved':False})
            if m.faces:
                builder.emit('FRAME-'+key,'金属框扇与石窗台 '+key,m,'window',IMAGES,status,level,'obstacle',group='实开窗与框')
                builder.emit('GLASS-'+key,'窗洞玻璃填片 '+key,g,'window',IMAGES,status,level,group='窗玻璃')
            if not is_low and axis=='south' and face.length>16 and index in (1,2,3,4):
                units=MeshBuffer()
                for n in (1,3,5):
                    x=face.length*(n+.4)/7.
                    units.merge(ventilation(face,x,z),lambda x,y,z:(x,y,z))
                builder.emit('HVAC-'+key,'外机槽、散热格和实体托架 '+key,units,'equipment',IMAGES,'photo_estimated',level,
                             group='外立面设备')
        if round_bits.faces:
            # Lower photo class is the hall front grounded under the aligned bow windows.
            if index==0:
                emblem=Face((16.56,-.161),(14.80,-1.69))
                me=emblem.length*.37
                cluster=[]
                for angle in [j*math.tau/64 for j in range(65)]:
                    cluster.append(emblem.p(me+.180*math.cos(angle),L1+1.77+.180*math.sin(angle),-.080))
                round_bits.tube(cluster,.026,'stone_dark',12)
                for j in range(4):
                    height=L1+1.28-.072*j
                    emblem.band(round_bits,me-.62,me+.61-.12*j,height-.017,height+.021,-.090,-.062,'post')
            builder.emit('CURVED-FACADE-'+level,'东南圆角层带及立框 '+level,round_bits,'wall',IMAGES,'photo_estimated',level,'obstacle',group='圆角连续幕墙')
        if round_glass.faces:
            builder.emit('CURVED-GLAZE-'+level,'圆窗连续玻璃片 '+level,round_glass,'window',IMAGES,'photo_estimated',level,group='窗玻璃')
    return info


def roof(builder,assets):
    for key,lev,tbody in (('A2',ROOFS['A2_low'],'A2_roof'),('A6',ROOFS['A6_plate'],'A6_roof')):
        m=MeshBuffer()
        slab(m,assets['floors'][tbody],lev-.215,lev,'lining')
        loop=assets['shell'][key.lower()]
        for a,b in zip(loop,loop[1:]):
            if math.dist(a,b)<.032:continue
            face=Face(a,b)
            ht=.62 if key=='A2' else .645
            face.band(m,0,face.length,lev-.009,lev+ht,-.028,.164,'brick')
            face.band(m,-.008,face.length+.006,lev+ht-.032,lev+ht+.028,-.081,.193,'stone_light')
            face.band(m,.00,face.length,lev+.082,lev+.122,-.053,.017,'lining')
        builder.emit('ROOF-'+key,key+' 屋面、防水泛沿和女儿墙',m,'roof',IMAGES,'photo_estimated',group='高低屋顶')
    z=ROOFS['A6_plate']; top=ROOFS['roof_frame_candidate']
    m=MeshBuffer()
    m.box(11.25,16.72,7.73,13.45,top-.232,top,'lining')
    m.box(11.18,16.84,7.64,13.53,top-.117,top-.065,'stone_light')
    for x in (11.52,16.25):
        for y in (8.08,13.03):
            m.box(x-.131,x+.131,y-.132,y+.132,z-.016,top-.219,'brick')
            m.box(x-.203,x+.205,y-.194,y+.195,z,z+.132,'lining')
    for j in range(18):
        y=8.14+j*.28
        m.tube([(16.39,y,z+.017),(16.39,y,z+.910)],.018,'iron',11)
    m.tube([(16.39,8.05,z+.943),(16.39,13.00,z+.943)],.035,'frame',13)
    m.tube([(16.39,8.05,z+.261),(16.39,13.00,z+.261)],.012,'post',10)
    builder.emit('ROOF-EAST-FRAME','照片东端挑盖、实柱和栏杆',m,'roof_detail',IMAGES,'photo_estimated',group='高低屋顶')
    m=MeshBuffer()
    for x,y,w,h in ((-17.97,6.62,3.27,1.45),(4.85,8.5,2.94,.98),(-5.82,12.1,3.15,.58)):
        m.box(x-w/2,x+w/2,y-1.02,y+1.02,z,z+h,'panelling')
        m.box(x-w/2-.06,x+w/2+.06,y-1.08,y+1.08,z+h-.006,z+h+.096,'lining')
        for i in range(7):
            h1=z+.29+i*min(.062,h*.08)
            m.box(x-w*.32,x+w*.34,y-1.034,y-1.012,h1,h1+.019,'post')
    for i,(x,y) in enumerate(((-9.93,5.29),(-12.91,11.11),(7.02,5.10),(3.27,10.67))):
        m.tube([(x,y,z),(x,y,z+.356),(x+.268,y,z+.476),(x+.61,y,z+.476)],.080 if i%2 else .067,'iron',16)
        m.box(x-.092,x+.097,y-.083,y+.112,z,z+.138,'frame')
    builder.emit('ROOF-PENTHOUSES','分置设备、排气筒和小屋',m,'roof_detail',('HDQ-07','HDQ-20'),'inferred',group='高低屋顶')


def follow_grade(builder,site,ground_at):
    data=site['entrance']
    edge=data['entrance_wall_u']
    y=SITE_Y
    toe=data['stair_toe_u']
    land=edge+2.07
    a=ground_at(toe+.049,y)
    if a is None:raise ValueError('No external stair support')
    body=MeshBuffer()
    rail=MeshBuffer()
    steps=[]
    cols=3
    riser=(L1-a)/cols
    for i in range(cols):
        x1=toe-(toe-land)*i/cols
        x0=toe-(toe-land)*(i+1)/cols
        top=a+riser*(i+1)
        body.box(x0,x1,y-2.29,y+2.27,a-.12,top,'lining')
        body.box(x1-.082,x1+.027,y-2.273,y+2.254,top-.054,top,'stone_light')
        steps.append(((x0+x1)/2,y,top))
    body.box(edge-.052,land+.024,y-2.301,-3.807,L1-.266,L1,'lining')
    for s in (y-2.262,y+2.262):
        rail.tube([(x,s,z+.905) for x,_,z in steps]+[(land-.51,s,L1+.915)],.037,'post',12)
        for x,_,z in steps:
            rail.tube([(x,s,z+.004),(x,s,z+.886)],.020,'iron',9)
    builder.emit('ENTRY-THREE-STEPS','东入口三道踏步和门外平台',body,'stair',IMAGES,'photo_estimated','L1','support',group='东入口地面')
    builder.emit('ENTRY-STEP-RAIL','踏步实扶手',rail,'rail',IMAGES,'inferred','L1','obstacle',group='东入口地面')
    ramp=MeshBuffer()
    guard=MeshBuffer()
    v=data['ramp_center_v']
    x1=data['ramp_toe_u']
    x0=data['ramp_head_u']
    base=ground_at(x1,v)
    if base is None:raise ValueError('No ramp support')
    ramp_z=lambda x: L1+(base-L1)*(x-x0)/(x1-x0)
    p0=(x0,v-.576,L1);p1=(x1,v-.576,base)
    p2=(x1,v+.576,base);p3=(x0,v+.576,L1)
    top=[p0,p1,p2,p3]
    low=[(x,y,z-.196) for x,y,z in top]
    ramp.add(top+low,[(0,1,2,3),(7,6,5,4),(4,5,1,0),(3,2,6,7),(0,3,7,4),(5,6,2,1)],'lining')
    # Four physically seated supports hold the rising slab over the existing display grade.
    for step in (.12,.34,.58,.82):
        x=x0+(x1-x0)*step
        h=ramp_z(x)
        foot=ground_at(x,v)
        if foot is not None and h>foot+.14:
            ramp.box(x-.103,x+.110,v-.409,v+.412,foot-.099,h-.123,'lining')
            ramp.box(x-.173,x+.171,v-.456,v+.452,foot-.044,foot+.033,'stone_light')
    for i in range(19):
        x=x0+i*(x1-x0)/18
        h=ramp_z(x)
        for s in (-1,1):
            y=v+s*.56
            guard.tube([(x,y,h-.009),(x,y,h+.911)],.024,'iron',10)
    for s in (-1,1):
        y=v+s*.56
        guard.tube([(x0,y,L1+.915),(x1,y,base+.915)],.031,'post',14)
        guard.tube([(x0,y,L1+.508),(x1,y,base+.508)],.012,'iron',10)
    builder.emit('ENTRY-RAMP','沿东门的分离线形坡道',ramp,'site_detail',IMAGES,'photo_estimated','L1','support',group='东入口地面')
    builder.emit('RAMP-RAIL','坡道金属护栏',guard,'rail',IMAGES,'photo_estimated','L1','obstacle',group='东入口地面')
    return {'stair_treads':steps,'apron_start':[toe+.089,SITE_Y,a],'stair_top':[land-.52,SITE_Y,L1],
            'threshold':[edge,SITE_Y,L1],'ramp_ends':[list(p0),list(p1),list(p2),list(p3)],'ramp_grade':(L1-base)/(x1-x0),
            'ramp_body':[x0,x1,v,base],'full_apron_dx_m':data['stair_source_road_u']-toe}
