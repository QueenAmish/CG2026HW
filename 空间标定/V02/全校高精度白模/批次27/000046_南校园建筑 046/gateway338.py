"""Front door, signs and radial brick courses fitted to source images 058 / 059."""
import bpy,math
from math import sin,cos,pi
from fabric import seq
from courtyard338 import X,A,H
from joinery import rotate_xy
from mathutils import Vector

def text_mesh(part,text,x,y,z,size,material='dark',chinese=False,angle=0):
    f=bpy.data.curves.new('temporary-glyphs','FONT')
    if chinese:
        try:f.font=bpy.data.fonts.load('C:/Windows/Fonts/simhei.ttf',check_existing=True)
        except RuntimeError:pass
    f.body=text;f.size=size;f.align_x='CENTER';f.align_y='CENTER'
    f.resolution_u=3;f.extrude=.0016
    o=bpy.data.objects.new('Temporary letters',f);bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update();live=o.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m=live.to_mesh()
    v=[(x+cos(angle)*w.co.x-sin(angle)*w.co.y,y-w.co.z,z+sin(angle)*w.co.x+cos(angle)*w.co.y)for w in m.vertices]
    t=[list(p.vertices)for p in m.polygons]
    if t:part.mesh(v,t,material)
    live.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(f)

def plaques(d):
    # Facing south half and north half of the splayed opening, an oblique mounting is
    # important both for daylight and to keep the original stone and bronze edge returns.
    angle=math.atan2(1.763-.903,.958)
    for side in (-1,1):
        v=.48;u=side*(1.763-(1.763-.903)*v/.958)
        pt=(X-v,A+u)
        p=d.piece('east.sign.'+str(side),'plaque','out','USE PHOTO',at=pt,
                  ang=(pi/2-(pi/2-angle)*side),why='photo_estimated')
        if side>0:
            for j,label in enumerate(['统战团体办公室','民主党派办公室']):
                h=H+1.23+.586*j
                p.block(-.394,.394,-.038,0,h,h+.53,'bronze')
                p.block(-.382,.382,-.044,-.038,h+.012,h+.517,'gold')
                text_mesh(p,'中山大学',-.112,-.0454,h+.409,.061,'ink',True)
                text_mesh(p,'SUN YAT-SEN UNIVERSITY',-.112,-.0454,h+.365,.015,'ink')
                text_mesh(p,label,0,-.0454,h+.196,.095,'ink',True)
                for a in [-.356,.356]:
                    for k in [.043,.485]:p.rod((a,-.052,h+k),(a,-.043,h+k),.009,'bronze',9)
            p.block(-.034,.361,-.03,0,H+2.395,H+2.601,'cream')
            p.block(-.027,.354,-.038,-.03,H+2.402,H+2.595,'cobalt')
            text_mesh(p,'中大东北区',.166,-.0394,H+2.552,.045,'cream',True)
            text_mesh(p,'338',.161,-.0394,H+2.459,.126,'cream')
            p.block(-.121,.121,-.018,0,H+.889,H+1.177,'board')
            for i in range(8):p.center(0,-.0188,H+.963+i*.019,.154,.0017,.002,'iron')
        else:
            p.block(-.431,.431,-.045,0,H+1.763,H+2.431,'bronze')
            p.block(-.42,.42,-.049,-.045,H+1.775,H+2.42,'gold')
            text_mesh(p,'中山大学研究基地',0,-.0504,H+1.962,.087,'red',True)
            seq1='广东省人民政协理论研究会'
            for ch,theta in zip(seq1,seq(2.63,.51,len(seq1)-1)):
                text_mesh(p,ch,.382*cos(theta),-.0504,H+2.059+.249*sin(theta),.056,'ink',True,theta-pi/2)
        p.finish()
    p=d.piece('east.mounted_history','plaque','out','PHOTO DETAIL',at=(X,A-2.039),ang=pi/2,why='photo_estimated')
    # Four lobes of the cream identification tablet on the jamb.
    for r,depth,back,material in [(.18,-.14,-.093,'wood'),(.169,-.146,-.14,'cream'),(.15,-.148,-.146,'wood'),(.144,-.15,-.148,'cream')]:
        pts=[]
        for ang in seq(0,2*pi,88)[:-1]:
            rad=r*(.853+.147*cos(4*ang))
            pts.append((rad*cos(ang),H+1.669+rad*sin(ang)))
        p.extrude(pts,depth,back,material,'xz')
    text_mesh(p,'东北区338号',0,-.1514,H+1.738,.012,'wood',True)
    text_mesh(p,'马岗堂',0,-.1514,H+1.705,.029,'wood',True)
    text_mesh(p,'LINGNAN CHAPEL',0,-.1514,H+1.68,.016,'wood')
    for j in range(4):p.center(0,-.151,H+1.61+j*.013,.152-.009*j,.002,.0017,'flint')
    p.finish()
    for font in list(bpy.data.fonts):
        if font.filepath and 'simhei' in font.filepath.lower():bpy.data.fonts.remove(font,do_unlink=True)

def portal(d):
    frame=(X,A);ang=pi/2;z2=28.132
    p=d.piece('east.arch','arch','out','DETAIL USE DESIGN',at=frame,ang=ang,why='photo_estimated')
    def edge(t,v):
        return H+2.665-.076*(v/.958)+(.36-.248*v/.958)*(1-t*t)
    def width(v):return 1.763+(v/.958)*(.903-1.763)
    for sign in (-1,1):
        # The two splayed reveals are load-bearing masonry wedges.
        p.extrude([(sign*1.763,0),(sign*1.823,0),(sign*1.823,.958),(sign*.903,.958)],H,z2,'mortar')
        # Angle bricks in the sloping plane. Relieved horizontal and vertical joints.
        for row in range(36):
            z=H+.0732*row
            for j in range(6):
                v=.958*j/6;w=.958*(j+1)/6-.004
                q=[(sign*(width(v)-.009),v),(sign*(width(w)-.009),w),(sign*(width(w)+.001),w),(sign*(width(v)+.001),v)]
                p.extrude(q,z+.003,z+.07,['clay','fired','ochre'][(j*3+row+sign)%3],'xy')
    # The underside of the arch consists of actual fan-shaped brick strips from the wide outer
    # mouth onto the narrow segmental transom at the back. Upper solid closes onto the wall plate.
    for i in range(39):
        a=i*2/39-1;b=a+2/39
        ring=[(a,0),(b,0),(b,.958),(a,.958)]
        from fabric import BOX
        p.mesh([(t*width(v),v,edge(t,v))for t,v in ring]+[(t*width(v),v,z2)for t,v in ring],BOX,'mortar')
        for j in range(4):
            u=.958*j/4+.002;v=.958*(j+1)/4-.002
            c=[(a+.001,u),(b-.001,u),(b-.001,v),(a+.001,v)]
            p.mesh([(t*width(w),w,edge(t,w)+s)for s in (-.012,0)for t,w in c],BOX,'fired' if (i+j)%3 else 'clay')
        r0=a+.0016;r1=b-.0016
        x1=r0*1.763;x2=r1*1.763
        p.extrude([(x1,edge(r0,0)),(x2,edge(r1,0)),(x2+.045*r1,edge(r1,0)+.193),
              (x1+.045*r0,edge(r0,0)+.193)],-.025,.001,'soldier' if i%3 else 'fired','xz')
    # The horizontal courses step down to the extrados at either springing.
    for i in range(8):
        top=z2-.0764*i-.003;bottom=top-.07
        def course(x):return edge(x/1.808,0)+.198
        xs=seq(-1.822,1.822,16 if i%2 else 15)
        for j,(x0,x1) in enumerate(zip(xs,xs[1:])):
            l=x0+.003;r=x1-.003
            if max(course(l),course(r))>=top-.003:
                if min(course(l),course(r))>=top-.003:continue
                lim=1.808*math.sqrt((course(0)-top+.004)/.36)
                if r<0:r=-lim
                else:l=lim
            if r-l<.008:continue
            p.extrude([(l,max(bottom,course(l))),(r,max(bottom,course(r))),(r,top),(l,top)],
                      -.011,.001,'clay' if j%4 else 'fired','xz')
    p.finish(0)
    p=d.piece('east.frame','door','out','DETAIL USE DESIGN',at=frame,ang=ang,level='L1',why='photo_estimated')
    for u in [-.906,.812]:p.block(u,u+.094,.898,1.091,H,H+2.573,'dark')
    p.block(-.813,.813,.899,1.09,H+2.105,H+2.205,'dark')
    # Recessed jamb and head stops meet the exterior face of both leaves at closure.
    # Their V=1.011 back face leaves 1 mm to the revolving hardware.
    for s in (-1,1):
        p.block(*sorted([s*.751,s*.812]),.982,1.011,H,H+2.105,'dark')
        p.block(*sorted([s*.756,s*.812]),.977,.982,H,H+2.105,'blackwood')
    p.block(-.751,.751,.982,1.011,H+2.073,H+2.105,'dark')
    for j in range(16):
        a=-1+j*.125;b=a+.125
        y1=edge(a,.958);y2=edge(b,.958)
        p.extrude([(.906*a,y1-.08),(.906*b,y2-.08),(.906*b,y2+.016),(.906*a,y1+.016)],.887,1.094,'dark','xz')
        p.extrude([(.818*a,H+2.205),(.818*b,H+2.205),(.818*b,y2-.08),(.818*a,y1-.08)],
               .963,.981,'glazing','xz')
    for x in [-.405,0,.405]:
        p.center(x,.948,H+2.204,.028,.082,edge(x/.906,.958)-H-2.26,'dark')
    p.block(-.813,.813,.92,.984,H+2.382,H+2.415,'dark')
    p.rod((0,.438,H+2.901),(0,.438,H+2.791),.088,'bronze',16)
    p.rod((0,.438,H+2.82),(0,.438,H+2.766),.153,'cream',22)
    p.rod((0,.438,H+2.766),(0,.438,H+2.749),.13,'light',22)
    p.finish()
    opened=math.radians(67)
    for j,side in enumerate([-1,1]):
        at=rotate_xy(frame,ang,.778*side,1.047)
        p=d.piece('east.leaf'+str(j),'door_leaf','out','DETAIL USE DESIGN',at=at,
                  ang=pi+side*(pi/2-opened),level='L1',why='photo_estimated')
        w=.776
        for u in (0,w-.083):p.block(u,u+.083,-.035,.035,H+.013,H+2.098,'dark')
        for z,h in [(.013,.115),(.719,.071),(2.013,.085)]:
            p.block(.083,w-.083,-.035,.035,H+z,H+z+h,'dark')
        p.block(.083,w-.083,-.015,.015,H+.128,H+.719,'wood')
        p.block(.083,w-.083,-.007,.007,H+.79,H+2.013,'glazing')
        p.center(w*.5,0,H+.79,.022,.051,1.223,'dark')
        for z in [1.207,1.617]:p.center(w/2,0,H+z,w-.166,.054,.021,'dark')
        for yy in [-.024,.024]:
            for v in [.103,w-.103]:
                p.center(v,yy,H+.132,.031,.023,.586,'dark')
            for z in [.15,.675]:p.center(w/2,yy,H+z,.556,.023,.027,'dark')
        p.rod((w-.063,-.087,H+.979),(w-.063,.087,H+.979),.016,'brass')
        for yy in [-.081,.081]:
            p.rod((w-.064,yy,H+.979),(w-.183,yy,H+.979),.014,'steel')
            p.center(w-.063,yy*.466,H+.863,.032,.008,.192,'brass')
        for zz in [.168,1.164,1.847]:
            p.rod((0,0,H+zz),(0,0,H+zz+.109),.035,'bronze',16)
        p.block(.004,w-.003,-.029,.029,H+.006,H+.013,'blackwood')
        if side<0:
            # The projecting astragal covers a four-millimetre meeting gap. Its
            # tongue stands proud of the other moving leaf, below the head stop.
            p.block(w-.027,w-.001,-.043,-.035,H+.013,H+2.068,'dark')
            p.block(w-.027,w+.023,-.055,-.043,H+.013,H+2.068,'dark')
            p.block(w-.022,w+.018,-.059,-.055,H+.018,H+2.061,'blackwood')
        o=p.finish();o['swivel_point_xyz']=d.world(*at,H);o['sweep_to_closed']=side*opened
    d.portals.append(dict(id='east.frame',kind='door',level='L1',center=d.world(11.234,A,H),
           axis_rad=ang,width=1.806,clear_width=2*(.778-.713*cos(opened)-.098*sin(opened)),height=2.073,open_deg=67))
    plaques(d)
