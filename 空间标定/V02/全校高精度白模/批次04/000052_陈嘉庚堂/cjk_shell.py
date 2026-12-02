"""Editable masonry, tiled roofs, daylight openings and the west approach at 341."""
from __future__ import annotations
import math
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from cjk_dimensions import (HALF_LENGTH,HALF_WIDTH,B1,L1,L2,ROOF_ELEVATIONS,UPPER,ROOF_WEST_RIDGE_X,WALL,
                            WELL_Y,SIGN_X,PORCH_EDGE_X,FIRST_STAIR_X,EXTERNAL_Y)
from metric_geometry import Face,MeshBuffer,Port

PHOTO={'W':('CJK-05','CJK-09','CJK-11'),'S':('CJK-08','CJK-03'),'N':('CJK-05','CJK-15'),'E':('CJK-03','CJK-15')}


def window_specs(level):
    if level=='B1':
        return {'W':[(y,1.01,17.91,18.93,'well') for y in WELL_Y]+[(4.39,.47,18.14,18.60,'vent')],
                'S':[(-5.56,.82,17.96,18.84,'grill'),(-1.65,1.03,18.03,18.88,'grill'),(2.55,.82,18.04,18.85,'grill'),(6.78,.62,18.21,18.88,'vent')],
                'N':[(-4.37,.73,18.04,18.86,'grill'),(.41,.88,18.12,18.85,'grill'),(5.43,.66,18.28,18.85,'vent')],
                'E':[(-2.42,.62,18.543,18.954,'vent'),(1.9,.58,18.547,18.954,'vent')]}
    if level=='L1':
        return {'W':[(4.22,.62,L1+.67,L1+1.70,'narrow'),(2.04,.91,L1+.43,L1+2.04,'tall'),
                     (-2.03,.91,L1+.43,L1+2.02,'tall'),(-4.29,.64,L1+.64,L1+1.72,'narrow')],
                'S':[(-5.72,.85,L1+.51,L1+2.03,'halfopen'),(-1.96,1.04,L1+.48,L1+2.05,'tall'),
                     (2.24,1.08,L1+.49,L1+2.03,'tall'),(6.29,.93,L1+.56,L1+2.02,'tall')],
                'N':[(-5.37,.86,L1+.54,L1+2.01,'tall'),(-1.22,1.08,L1+.48,L1+2.04,'tall'),
                     (2.91,.95,L1+.54,L1+2.04,'tall'),(6.75,.84,L1+.61,L1+2.00,'tall')],
                'E':[(-2.87,.82,L1+.65,L1+2.,'tall'),(.41,.94,L1+.55,L1+2.02,'tall'),(2.96,.83,L1+.62,L1+1.99,'tall')]}
    return {'W':[(v,.94,L2+.53,L2+1.76,'upper') for v in (2.03,0.,-2.03)],
            'S':[(u,.98,L2+.53,L2+1.70,'halfopen' if j==0 else 'upper') for j,u in enumerate((-5.29,-1.89,2.12,5.43))],
            'N':[(u,.94,L2+.57,L2+1.71,'upper') for u in (-5.04,-1.11,2.55,5.95)],
            'E':[(v,.93,L2+.61,L2+1.73,'upper') for v in (-2.35,.05,2.40)]}


def rectangle_faces(xmin,ymin,xmax,ymax,trim=.34):
    return {'S':Face((xmin,ymin),(xmax,ymin)),
            'N':Face((xmax,ymax),(xmin,ymax)),
            'E':Face((xmax,ymin+trim),(xmax,ymax-trim)),
            'W':Face((xmin,ymax-trim),(xmin,ymin+trim))}


def facade_s(face,direction,a):
    if direction=='W': return face.center[1]-a
    if direction=='E': return a-face.center[1]
    if direction=='S': return a-face.center[0]
    return face.center[0]-a


def surface_window(face,a,width,zmin,zmax,style):
    frame=MeshBuffer()
    stone=.041 if style in {'well','grill','vent'} else .052
    low,high=a-width/2,a+width/2
    for e in (low,high):
        face.band(frame,e-.021,e+.052,zmin+.019,zmax-.000,.041,.143,'frame')
    for z in (zmin+.026,zmax-.036):
        face.band(frame,low+.014,high-.018,z-.034,z+.026,.041,.144,'frame')
    face.band(frame,low-.074,high+.075,zmin-.061,zmin-.010,-.105,.198,'stone_light')
    face.band(frame,low-.040,high+.045,zmin-.076,zmin-.061,-.061,.174,'lining')
    for px in (low-.043,high+.008):
        face.band(frame,px-.015,px+.028,zmin+.037,zmax+.006,-.013,.013,'brick')
    if style in ('well','grill','vent'):
        for t in range(1,6):
            x=low+width*t/6
            face.line(frame,[(x,zmin+.052),(x,zmax-.053)],.014,'iron',.084,8)
        for z in (zmin+.30*(zmax-zmin),zmin+.64*(zmax-zmin)):
            face.band(frame,low+.029,high-.035,z-.021,z+.022,.065,.112,'frame')
    else:
        mut=.53*width
        face.band(frame,low+mut-.023,low+mut+.018,zmin+.042,zmax-.057,.057,.135,'frame')
        for point in (low+.245*width,high-.236*width):
            face.band(frame,point-.012,point+.014,zmin+.042,zmax-.053,.092,.118,'frame')
        parts=5 if style=='tall' else 4
        for j in range(1,parts):
            z=zmin+(zmax-zmin)*j/parts
            face.band(frame,low+.028,high-.028,z-.010,z+.014,.089,.132,'frame')
        if style=='halfopen':
            # The southwest photo shows a casement turned outwards.
            hanging=width*.48
            hinge=low+.023
            a0=.035
            ang=math.radians(53.)
            def point(x,z,d):
                return face.p(hinge+x*math.cos(ang)+d*math.sin(ang),z,a0-x*math.sin(ang)+d*math.cos(ang))
            f=Face(point(0,0,0)[:2],point(hanging,0,0)[:2])
            for s in (.02,hanging-.023):
                f.band(frame,s-.019,s+.018,zmin+.066,zmax-.044,.002,.036,'post')
            for j in range(5):
                z=zmin+.064+(zmax-zmin-.116)*j/4
                f.band(frame,.024,hanging-.026,z-.015,z+.015,.003,.038,'post')
            f.band(frame,.028,hanging-.030,zmin+.067,zmax-.051,.015,.024,'glass_mid')
    fill=MeshBuffer()
    face.band(fill,low+.043,high-.038,zmin+.061,zmax-.052,.169,.184,'glass_mid')
    return frame,fill


def west_door(face,center,spring,rise,half):
    m=MeshBuffer()
    left,right=center-half,center+half
    for s in (left+.038,right-.044):
        face.band(m,s-.049,s+.035,L1+.012,spring+.009,.018,.127,'post')
        face.band(m,s-.025,s+.021,L1+.013,spring+.011,-.037,.064,'stone_dark')
    face.fan(m,center,spring,half-.020,rise-.006,.058,24,'post',depth=.019)
    face.fan(m,center,spring,half+.034,rise+.037,.141,25,'stone',depth=-.044)
    face.fan(m,center,spring,half+.177,rise+.179,.086,26,'brick',depth=-.017)
    # Split leaves retained in open pose, around their actual jambs.
    for direction,s in ((1,left+.054),(-1,right-.056)):
        origin=face.p(s,L1+.02,.157)
        yaw=math.radians(87.)
        tangent=(math.cos(yaw)*direction*face.u[0]+math.sin(yaw)*face.n[0],
                 math.cos(yaw)*direction*face.u[1]+math.sin(yaw)*face.n[1])
        n=(-tangent[1],tangent[0])
        def m3(u,v,z): return (origin[0]+u*tangent[0]+v*n[0],origin[1]+u*tangent[1]+v*n[1],z)
        leaf=half-.043
        m.box(.004,leaf,-.036,.031,L1+.026,spring+.028,'post',matrix=m3)
        for f in (.19,.53,.79):
            m.box(leaf*.11,leaf*.89,-.049,-.034,L1+.11+f*1.69,L1+.16+f*1.69,'frame',matrix=m3)
        m.tube([m3(leaf-.104,-.060,L1+1.012),m3(leaf-.22,-.060,L1+1.012)],.014,'iron',8)
        for ht in (L1+.18,spring-.26):
            m.tube([m3(.014,0,ht-.032),m3(.014,0,ht+.035)],.016,'iron',12)
    # Pale sill lands on the same level as porch and interior floor.
    face.band(m,left-.06,right+.06,L1-.082,L1,-.110,.241,'lining')
    return m


def division_band(face,z):
    m=MeshBuffer()
    face.band(m,.003,face.length-.003,z-.051,z-.009,-.027,.022,'lining')
    for i in range(1,int(face.length/.125)):
        s=i*.125
        face.band(m,s+.002,s+.115,z+.008,z+.070,-.023,.011,'brick')
        face.band(m,s+.019,s+.089,z-.095,z-.054,-.015,.004,'alt')
    return m


def shell(builder):
    sets={
        'B1':((-HALF_LENGTH,-HALF_WIDTH,HALF_LENGTH,HALF_WIDTH),16.64,L1),
        'L1':((-HALF_LENGTH,-HALF_WIDTH,HALF_LENGTH,HALF_WIDTH),L1,L2),
        'L2':(UPPER,L2,ROOF_ELEVATIONS['upper_eaves_z']+.24),
    }
    probes=[]
    door_data={'center_v_m':0.,'width_clear_m':1.57,'base_display_z_m':L1,'spring_z_m':L1+1.76,'crown_z_m':L1+2.315}
    for level,(bounds,z0,z1) in sets.items():
        for direction,face in rectangle_faces(*bounds,trim=WALL).items():
            items=window_specs(level)[direction]
            ports=[]
            for idx,(a,w,bottom,top,style) in enumerate(items):
                s=facade_s(face,direction,a)
                ports.append(Port(s-w*.5,s+w*.5,bottom,top))
                frame,glass=surface_window(face,s,w,bottom,top,style)
                key=f'{level}-{direction}-{idx+1:02d}'
                confidence='photo_estimated' if direction in ('W','S') else 'inferred'
                builder.emit('FRAME-'+key,'格扇石窗台 '+key,frame,'window',PHOTO[direction],confidence,level,
                             'obstacle',group='立面木格')
                builder.emit('GLASS-'+key,'开口内独立玻璃 '+key,glass,'window',PHOTO[direction],confidence,level,group='窗玻璃')
                px=face.p(s+.23*w,bottom+.47*(top-bottom),-.20)
                probes.append({'id':key,'expected':'GLASS-'+key,'xy_z':list(px),'direction':list(face.n)})
            if direction=='W' and level=='L1':
                s=facade_s(face,direction,0.)
                half=.785
                spring=door_data['spring_z_m']
                rise=.555
                ports.append(Port(s-half,s+half,L1,spring,rise))
                builder.emit('WEST-ARCH','西拱门拱券与分叶木门',west_door(face,s,spring,rise,half),'door',PHOTO[direction],
                             'photo_estimated',level,'obstacle',group='外墙与门')
            confidence='photo_estimated' if direction in ('W','S') else 'inferred'
            wall_high = ({'S':21.970,'N':21.984,'E':22.105,'W':22.073}[direction]) if level=='L1' else z1
            m=face.wall(z0,wall_high,WALL,ports,masonry=True)
            if direction in ('W','E'):
                # Tie the stretcher courses around each end instead of leaving a smooth trimmed strip.
                x=bounds[0] if direction=='W' else bounds[2]
                for sign in (-1,1):
                    edge=bounds[1] if sign<0 else bounds[3]
                    inner=edge-sign*(WALL-.0018)
                    a,b=sorted((edge,inner))
                    xo=(x-.0125,x+.001) if direction=='W' else (x-.001,x+.0125)
                    for r in range(max(0,int((wall_high-z0)/.071))):
                        zb=z0+r*.071+.0021
                        cut=a+(.113 if r%2 else .223)
                        for p,q in ((a+.004,cut-.0032),(cut+.0031,b-.002)):
                            m.box(*xo,p,q,zb,min(wall_high-.008,zb+.063),'brick' if r%7 else 'alt')
            builder.emit(f'WALL-{level}-{direction}',f'{level} {direction} 砖墙与实开口',m,'wall',PHOTO[direction],confidence,
                         level,'obstacle',group='外墙与门')
            if level=='B1':
                builder.emit('BAND-'+direction,'台基线脚 '+direction,division_band(face,L1-.241),'wall_base',PHOTO[direction],
                             confidence,level,group='外墙与门')
    return {'window_probes':probes,'entry_arch':door_data}


def blend(a,b,t): return a+(b-a)*t


def patch_point(s,t,eave,high,sag=.14):
    a,b=map(Vector,eave)
    c,d=map(Vector,high)
    p=a.lerp(b,s).lerp(c.lerp(d,s),t)
    p.z=blend(blend(a.z,b.z,s),blend(c.z,d.z,s),t**1.15)
    p.z+=sag*(1.-t)**2*abs(2*s-1)**4
    return p


def roof_patch(eave,high,turn=None,profile=None):
    def p(s,t):
        if turn is None:
            q=patch_point(s,t,eave,high)
        elif t<=.55:
            q=patch_point(s,t/.55,eave,turn)
        else:
            q=patch_point(s,(t-.55)/.45,turn,high,sag=0.)
        if profile is not None:
            q.z+=profile(s)*(1.-t)**3.2
        return q
    roof=MeshBuffer()
    rows=16
    bays=max(10,math.ceil((Vector(eave[1])-Vector(eave[0])).length/.26))
    outer=[p(i/bays,j/rows) for j in range(rows+1) for i in range(bays+1)]
    cells=[(j*(bays+1)+i,j*(bays+1)+i+1,(j+1)*(bays+1)+i+1,(j+1)*(bays+1)+i) for j in range(rows) for i in range(bays)]
    roof.add(outer,cells,'roof',True)
    roof.add([p-Vector((0,0,.16)) for p in outer],[tuple(reversed(face)) for face in cells],'panelling',True)
    s0=0.; eave_cap=[]
    for i in range(bays+1):
        edge_point=p(i/bays,0)
        eave_cap.append(edge_point-Vector((0,0,.074)))
    roof.tube(eave_cap,.072,'post',12)
    for k in range(bays):
        s=(k+.50)/bays
        if s<.004 or s>.997: continue
        points=[p(s,j/22)+Vector((0,0,.046)) for j in range(23)]
        if (points[-1]-points[-2]).length<.005:
            points[-1]=points[-2].lerp(points[-1],.8)
        roof.tube(points,.056,'tile' if k%9 else 'ridge',10)
        for r in range(1,9):
            t=(r+.028*(k%3))/9
            c=p(s,t)+Vector((0,0,.046))
            ahead=p(s,min(t+.009,1))+Vector((0,0,.046))
            late=p(s,max(t-.009,0))+Vector((0,0,.046))
            roof.tube([late,c,ahead],.062,'tile',10)
        tile_end=points[0]; t=(points[1]-tile_end).normalized()
        roof.tube([tile_end-t*.078,tile_end-t*.030,tile_end+t*.007],[.046,.070,.064],'ridge',14)
        roof.tube([tile_end-t*.084,tile_end-t*.073],.037,'roof',12)
    return roof


def corners(bounds,z):
    a,b,c,d=bounds
    return [(a,b,z),(c,b,z),(c,d,z),(a,d,z)]


def add_roofs(builder):
    low_o=corners((-HALF_LENGTH-.70,-HALF_WIDTH-.67,HALF_LENGTH+.66,HALF_WIDTH+.70),ROOF_ELEVATIONS['lower_eaves_z']-.255)
    low_i=corners((UPPER[0]-.02,UPPER[1]-.02,UPPER[2]+.02,UPPER[3]+.02),L2+.185)
    top_o=corners((UPPER[0]-.63,UPPER[1]-.66,UPPER[2]+.67,UPPER[3]+.68),ROOF_ELEVATIONS['upper_eaves_z'])
    top_i=corners((-2.66,-1.66,.91,1.69),ROOF_ELEVATIONS['upper_eaves_z']+1.52)
    main_z=ROOF_ELEVATIONS['upper_ridge_z']
    crest={0:(ROOF_WEST_RIDGE_X,-1.66,main_z),1:(ROOF_WEST_RIDGE_X,-1.66,main_z),
           2:(ROOF_WEST_RIDGE_X,1.69,main_z),3:(ROOF_WEST_RIDGE_X,1.69,main_z)}
    for j,side in enumerate(('S','E','N','W')):
        k=(j+1)%4
        status='photo_estimated' if side in ('W','S') else 'inferred'
        refs=('CJK-03','CJK-05','CJK-08')
        def west_main_eave(s):
            y=abs(blend(low_o[j][1],low_o[k][1],s))
            t=min(1.,max(0.,(y-3.61)/1.10))
            return .255*(1.-t*t*(3.-2.*t))
        m=roof_patch([low_o[j],low_o[k]],[low_i[j],low_i[k]],profile=west_main_eave if side=='W' else None)
        builder.emit(f'WAIST-ROOF-{side}',f'{side} 绿瓦腰檐',m,'roof',refs,status,group='腰檐与椽')
        if side in ('W','E'):
            m=roof_patch([top_o[j],top_o[k]],[crest[j],crest[k]],turn=[top_i[j],top_i[k]])
            builder.emit(f'UPPER-SLOPE-{side}',f'{side} 整坡与主脊连接',m,'roof',refs,status,group='中楼顶瓦')
        else:
            m=roof_patch([top_o[j],top_o[k]],[top_i[j],top_i[k]])
            builder.emit(f'UPPER-EAVE-{side}',f'{side} 上檐瓦坡',m,'roof',refs,status,group='中楼顶瓦')
            m=MeshBuffer()
            f=Face(top_i[j][:2],top_i[k][:2]); high=crest[j]
            width=f.length
            peak=(high[0]-top_i[j][0])*f.u[0]
            f.prism(m,[(0,top_i[j][2]),(width,top_i[k][2]),(peak,high[2]-.055)],-.02,.12,'brick')
            f.line(m,[(0,top_i[j][2]),(peak,high[2]-.048),(width,top_i[k][2])],.052,'ridge',-.075,13)
            f.line(m,[(width*.28,top_i[j][2]+.05),(width*.72,top_i[j][2]+.05)],.031,'stone',-.044,9)
            for i in range(7):
                a=width*(.36+.045*i)
                f.band(m,a-.024,a+.025,top_i[0][2]+.071,top_i[0][2]+.276,-.051,.003,'post')
            builder.emit(f'GABLE-{side}','山边砖与脊边口 '+side,m,'roof_detail',refs,status,group='中楼顶瓦')
    ridge=MeshBuffer()
    cx=ROOF_WEST_RIDGE_X
    ridge.box(cx-.096,cx+.096,-1.78,1.83,main_z-.068,main_z+.025,'ridge')
    ridge.tube([(cx,-1.78,main_z+.046),(cx,1.83,main_z+.046)],.079,'tile',18)
    for k in range(22):
        y=-1.63+.155*k
        ridge.box(cx-.074,cx+.074,y-.020,y+.024,main_z+.072,main_z+.179,'stone_dark')
    ridge.tube([(cx,-1.665,main_z+.185),(cx,1.665,main_z+.185)],.032,'ridge',12)
    for s in (-1,1):
        ridge.tube([(cx,s*1.64,main_z+.151),(cx,s*1.81,main_z+.144),(cx,s*1.91,main_z+.194)],.058,'ridge',14)
    builder.emit('RIDGE-MAIN','主屋脊与穿空脊口',ridge,'roof_detail',('CJK-03','CJK-05'),'photo_estimated',group='中楼顶瓦')
    m=MeshBuffer()
    x,y=-4.52,2.39
    top=ROOF_ELEVATIONS['chimney_preview_z']
    # Under flashing, the base penetrates the saved roof surface at its lowest corner.
    verts,faces=[],[]
    for obj in (ob for ob in builder.objects.values() if ob.get('role')=='roof'):
        offset=len(verts)
        verts.extend(tuple(v.co) for v in obj.data.vertices)
        faces.extend(tuple(offset+i for i in p.vertices) for p in obj.data.polygons)
    roof_tree=BVHTree.FromPolygons(verts,faces)
    base_corners=[]
    chimney_ring=((-.237,-.169),(.237,-.169),(.237,.169),(-.237,.169))
    for dx,dy in chimney_ring:
        target=Vector(builder.xyz((x+dx,y+dy,28.5)))
        touch=roof_tree.ray_cast(target,Vector((0,0,-1)),6.)[0]
        if touch is None:
            raise ValueError('Chimney footprint misses the roof surface')
        base_corners.append((x+dx,y+dy,touch.z))
    base=min(p[2] for p in base_corners)-.065
    m.box(x-.217,x+.219,y-.149,y+.147,base,top-.09,'mortar')
    for j in range(max(1,math.ceil((top-.10-base)/.053))):
        z=base+j*.053
        m.box(x-.223,x+.224,y-.154,y+.151,z,min(z+.049,top-.097),'brick' if j%4 else 'alt')
    for a,b in zip(base_corners,base_corners[1:]+base_corners[:1]):
        m.add([(a[0],a[1],a[2]+.013),(b[0],b[1],b[2]+.013),
               (b[0],b[1],b[2]+.088),(a[0],a[1],a[2]+.088)],[(0,1,2,3)],'stone')
    m.box(x-.279,x+.284,y-.213,y+.219,top-.110,top-.050,'stone_dark')
    for s in (-1,1):
        m.box(x+s*.178-.047,x+s*.178+.047,y-.140,y+.145,top-.050,top+.071,'stone')
    m.prism([(x-.255,y-.180),(x+.255,y-.180),(x+.263,y+.188),(x-.263,y+.188)],top+.069,top+.116,'lining')
    builder.emit('CHIMNEY','旧照北侧烟囱预览',m,'roof_detail',('CJK-03','CJK-05'),'photo_estimated',group='中楼顶瓦')


def stair_pair(builder,site):
    walking=[]
    for i,r in enumerate(site['route_approaches'],1):
        y,z=r['lane'],r['foot_z']
        width=.585
        steps=8
        dx=(PORCH_EDGE_X-FIRST_STAIR_X)/steps
        up=(L1-z)/steps
        m,sides=MeshBuffer(),MeshBuffer()
        for j in range(steps):
            a=FIRST_STAIR_X+j*dx
            top=z+(j+1)*up
            material='lining' if j%2 else 'stone_light'
            m.box(a,a+dx,y-width,y+width,17.91,top,material)
            m.box(a-.014,a+.019,y-width+.011,y+width-.011,top-.040,top,'lining')
            for q in (-1,1):
                flank=y+q*(width+.075)
                sides.box(a-.001,a+dx,flank-.072,flank+.072,17.95,top+.14,'brick')
                sides.box(a-.004,a+dx,flank-.081,flank+.082,top+.139,top+.18,'stone_light')
                pos=flank+q*.072
                for row in range(max(0,int((top+.09-18.02)/.067))):
                    yy=sorted((pos-.001*q,pos+.011*q)); zz=18.02+row*.067
                    split=a+dx*(.47 if row%2 else .70)
                    sides.box(a+.003,split-.003,*yy,zz,zz+.060,'brick')
                    sides.box(split+.003,a+dx-.004,*yy,zz,zz+.060,'alt' if row%6==2 else 'brick')
        builder.emit(f'ENTRY-FLIGHT-{i}',f'西阶 {i} 花岗岩实体踏面',m,'stair',('CJK-05','CJK-08','CJK-09'),'photo_estimated','L1','support',group='西门场地')
        builder.emit(f'ENTRY-CHEEK-{i}',f'西阶 {i} 短护墙',sides,'wall_base',('CJK-08','CJK-09'),'photo_estimated','L1','obstacle',group='西门场地')
        foot=[(FIRST_STAIR_X+(j+.53)*dx,y,z+(j+1)*up) for j in range(steps)]
        walking.append({'lane':y,'start':r['from_road_x'],'stair_foot_z':z,'treads':foot})
    m=MeshBuffer()
    m.box(PORCH_EDGE_X,-HALF_LENGTH+.022,-3.638,3.638,L1-.228,L1,'lining')
    m.box(PORCH_EDGE_X+.023,-HALF_LENGTH+.028,-1.28,1.28,16.70,L1-.229,'brick')
    for y in (-3.55,3.55):
        m.box(PORCH_EDGE_X+.153,-HALF_LENGTH-.13,y-.12,y+.12,17.93,L1-.220,'brick')
    builder.emit('PORCH-LANDING','双阶相接的西门同高平台',m,'floor',('CJK-05','CJK-08','CJK-09'),'photo_estimated','L1','support',group='西门场地')
    return walking


def plaque_and_site(builder,assets):
    terrain=assets['terrain']
    m=MeshBuffer()
    m.vertices.extend(tuple(x) for x in terrain['vertices'])
    m.faces.extend(tuple(x) for x in terrain['faces'])
    m.colors.extend(terrain['materials'])
    m.smooths.extend(False for _ in terrain['faces'])
    builder.emit('SITE-REFERENCE-DISPLAY','冻结地形局部接地和步行铺面',m,'site',('CJK-02','CJK-08'),'photo_estimated',walk='support',group='近场地面与道路')
    m=MeshBuffer()
    for y in WELL_Y:
        m.box(-HALF_LENGTH-.742,-HALF_LENGTH+.001,y-.683,y+.683,17.777,17.842,'lining')
        for shift in (-1,1):
            q=y+shift*.686
            m.box(-HALF_LENGTH-.740,-HALF_LENGTH-.03,q-.052,q+.059,17.825,18.164,'brick')
            m.box(-HALF_LENGTH-.751,-HALF_LENGTH-.017,q-.070,q+.073,18.157,18.197,'stone_light')
        for j in range(2):
            x=-HALF_LENGTH-.72+j*.168
            m.box(x,x+.168,y-.57,y+.57,17.841,18.153-j*.139,'lining')
        x=-HALF_LENGTH-.331
        for j in range(10):
            yy=y-.533+j*.115
            m.tube([(x,yy,17.855),(-HALF_LENGTH-.071,yy,17.855)],.009,'iron',8)
    builder.emit('SUNLIGHT-WELLS','两处半地下西窗的实体窗井',m,'site_detail',('CJK-05','CJK-09'),'photo_estimated',walk='support',group='西门场地')
    sign=MeshBuffer()
    sign.box(SIGN_X,SIGN_X+.92,-1.485,1.485,17.91,L1-.056,'brick')
    for k in range(23):
        ht=17.969+k*.0681
        if ht>L1-.090: continue
        for i in range(15):
            y=-1.48+i*.205-((k%2)*.096)
            a,b=max(y,-1.478),min(y+.195,1.478)
            if a<b:
                sign.box(SIGN_X-.015,SIGN_X+.001,a,b,ht,ht+.062,'alt' if (i+k*3)%8==2 else 'brick')
    for y in (-1.38,1.38):
        sign.box(SIGN_X-.042,SIGN_X+.934,y-.184,y+.184,17.99,L1+.031,'brick')
        sign.box(SIGN_X-.075,SIGN_X+.956,y-.201,y+.201,L1+.025,L1+.101,'lining')
        for row in range(3):
            ht=L1-.868+.222*row
            sign.box(SIGN_X-.084,SIGN_X-.041,y-.117,y+.117,ht-.101,ht+.102,'panelling')
            for j in range(4):
                a=(j/4)*math.tau
                radius=.063
                points=[(SIGN_X-.100,y+radius*math.cos(a+i*.19),ht+radius*math.sin(a+i*.19)) for i in range(6)]
                sign.tube(points,.010,'ridge',8)
    builder.emit('SIGN-PARAPET','西平台矮墙与两侧釉面砖花',sign,'wall_base',('CJK-05','CJK-08','CJK-11'),
                 'photo_estimated','L1','obstacle',group='西门场地')
    m=MeshBuffer()
    face=SIGN_X-.091
    zc=L1-.487
    wid,ht=1.872,.268
    cut=.012
    def uv(uv,depth):
        u,v=uv
        return (face+depth,(.50-u)*wid,zc+(v-.5)*ht)
    plaque=assets['plaque']
    for triangle in plaque['surface_triangles']:
        m.add([uv(t,0) for t in triangle],[(0,1,2)],'stone_light')
    for triangle in plaque['groove_triangles']:
        m.add([uv(t,cut) for t in triangle],[(0,1,2)],'stone_dark')
    for edge in plaque['groove_edges']:
        for p,q in zip(edge['coordinates'],edge['coordinates'][1:]):
            m.add([uv(p,0),uv(q,0),uv(q,cut),uv(p,cut)],[(0,1,2,3)],'stone')
    for y in (-wid*.5-.022,wid*.5+.022):
        m.box(face-.013,face+.106,y-.026,y+.026,zc-ht/2-.043,zc+ht/2+.043,'stone')
    for z in (zc-ht/2-.025,zc+ht/2+.025):
        m.box(face-.013,face+.106,-wid*.5-.002,wid*.5+.002,z-.025,z+.025,'stone')
    builder.emit('PLAQUE-INSCRIBED','陳嘉庚紀念堂实拍阴刻云石匾',m,'inscription',('CJK-05','CJK-11'),
                 'photo_estimated','L1',group='西门场地')
    checks=[]
    for item in plaque['letters_probes']:
        checks.append({'label':item['glyph'],'xy_z':uv(item['uv'],-.22),'expected_depth_m':cut})
    checks.extend({'label':'石面','xy_z':uv(p,-.22),'expected_depth_m':0.} for p in plaque['white_face_probes'])
    return {'front_x_m':face,'groove_depth_preview_m':cut,'source_sha256':plaque['reference_sha256'],'probe_points':checks}


def street_lamp(builder, ground):
    m=MeshBuffer();x,y=-12.15,-4.52
    z=ground(x,y)
    m.lathe(x,y,[(z,.155),(z+.068,.164),(z+.165,.115),(z+.331,.094),(z+.51,.057),(z+2.03,.039),(z+2.24,.057)],'iron',25)
    for s in (-1,1):
        d=.47*s
        pts=[(x,y,z+1.91),(x-.010,y+d*.33,z+1.93),(x-.017,y+d*.73,z+2.08), (x-.017,y+d,z+2.233)]
        m.tube(pts,[.038,.024,.021,.029],'iron',12)
        # Tight secondary scroll and rail are separate solid castings.
        scroll=[(x-.013,y+d*(.65+.16*math.cos(a)),z+2.016+.128*math.sin(a)) for a in [j*.29 for j in range(18)]]
        m.tube(scroll,.012,'iron',10)
    for y1,height in ((y,z+2.245),(y-.47,z+2.220),(y+.47,z+2.220)):
        m.lathe(x,y1,[(height,.072),(height+.047,.129),(height+.203,.081),(height+.232,.108)],'glass_mid',10)
        m.lathe(x,y1,[(height+.207,.104),(height+.245,.127),(height+.310,.043),(height+.337,.030)],'post',12)
        for j in range(5):
            t=j*math.tau/5
            m.tube([(x+.072*math.cos(t),y1+.072*math.sin(t),height+.023),
                    (x+.113*math.cos(t),y1+.113*math.sin(t),height+.066),
                    (x+.075*math.cos(t),y1+.075*math.sin(t),height+.216)],.008,'post',8)
    builder.emit('WEST-LAMP','西南步道三头灯实体',m,'site_detail',('CJK-08','CJK-09'),'photo_estimated',walk='obstacle',group='西门场地')
