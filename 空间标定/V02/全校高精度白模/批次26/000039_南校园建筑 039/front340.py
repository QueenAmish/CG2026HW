"""The five bays of No. 340. West and south use the 2026 published photographs.
The door crest, scroll gate, sills and lintel stones are individual physical components.
"""
from math import atan2,sin,cos,pi
import bpy,math
from mathutils import Vector
from fabric import seq
from joinery import rotate_xy,leaf,wood_window,vent,bond,jamb_panel

def stone_header(p,x,z,w,crown=True):
    # Flat splayed brick lintel and the tapered limestone keystone photographed above the sash.
    n=15 if w>1.034 else 11
    for j in range(n):
        t=-1+2*j/n;v=t+2/n-.006
        s=.5*w+.041
        p.extrude([(x+s*t,z),(x+s*v,z),(x+(s+.052)*v,z+.169),(x+(s+.052)*t,z+.169)],
                    -.028,.00,'soldier' if j%3 else 'fired','xz')
    if crown:p.extrude([(x-.049,z+.002),(x+.049,z+.002),(x+.084,z+.222),(x-.084,z+.222)],
                  -.048,-.026,'cream','xz')

def sash(d,side,key,u,z,w,h,frame,source,opened=0,high=False):
    # The broad light comprises a pair of two-column side-hung leaves.
    at,angle=frame
    pieces=1 if w<.863 else 2
    cells=(2,3 if high and w>1.11 else 4)
    wood_window(d,key,at,angle,u,z,w,h,sashes=pieces,panes=cells,header=False,
       sill='cream',frame='dark',opened=opened,source=source,why='photo_estimated' if side in 'SW' else 'inferred')
    p=d.piece(key+'.keystone','lintel','out',source,at=at,ang=angle)
    stone_header(p,u,z+h,w,crown=w>.855)
    # Exterior drip ledge, catches and metal surround.
    p.block(u-w/2-.038,u+w/2+.038,-.053,.039,z+h-.015,z+h+.012,'wood')
    p.block(u-w/2-.07,u+w/2+.07,-.131,-.065,z-.097,z-.024,'cream')
    p.finish()

def arch(p,ax,bx,z,rise,wide=False,load=True,top=23.162):
    """Shallow elliptical brick arc and spandrel. Nothing occupies the clear arch below it."""
    center=(ax+bx)/2;radius=(bx-ax)/2
    n=max(13,int((bx-ax)/.092))
    thick=.196 if wide else .159
    def edge(t):return z+rise*(1-t*t)
    def xu(t):return center+t*radius
    for i in range(n):
        a,b=2*i/n-1,2*(i+1)/n-1
        x1,x2=xu(a),xu(b);h1,h2=edge(a),edge(b)
        if load:
            p.extrude([(x1,h1),(x2,h2),(x2,top),(x1,top)],0,.339,'clay','xz')
            # Continuous brick intrados below the pale arch.
            p.extrude([(x1,h1),(x2,h2),(x2,h2+.07),(x1,h1+.07)],-.028,.345,
                      'soldier' if i%3 else 'fired','xz')
        c,e=a+.03*2/n,b-.03*2/n
        xa,xb=xu(c),xu(e);za,zb=edge(c),edge(e)
        pad=.03 if wide else .054
        p.extrude([(xa,za+.012),(xb,zb+.012),(xb+pad*e,zb+thick),
              (xa+pad*c,za+thick)],-.059,-.013 if not load else 0,'cream','xz')
    if not wide:
        p.extrude([(center-.06,z+rise),(center+.06,z+rise),(center+.091,z+rise+thick+.041),
                   (center-.091,z+rise+thick+.041)],-.081,-.058,'stone','xz')
    if load:
        # Horizontal courses and individual short vertical joints stop at the arc.
        for row in range(10):
            v=z+.175+row*.076
            if v+.071>=top:break
            for j in range(n//2+1):
                start=ax+(j-.5*(row%2))*.235;end=min(start+.226,bx)
                start=max(start,ax)
                if end-start<.02:continue
                if min(v-edge((u-center)/radius)for u in (start,end))>thick+.01:
                    p.block(start,end,-.012,0,v,v+.069,'clay' if j%5 else 'fired')

def shaft(d,key,u,bot,top,fr,struct=False,w=.416,source='PHOTO DESIGN',middle=True):
    p=d.piece(key,'pier','out',source,at=fr[0],ang=fr[1])
    p.block(u-w*.5,u+w*.5,-.093,.341 if struct else 0,bot,top,'mortar')
    n=int((top-bot)/.0771);pitch=(top-bot)/n
    for i in range(n):
        z0=bot+i*pitch
        p.block(u-w*.5,u+w*.5,-.102,-.093,z0+.0033,z0+pitch-.0033,'clay' if i%4 else 'fired')
        for a,b in [(u-w*.5-.008,u-w*.5),(u+w*.5,u+w*.5+.008)]:
            p.block(a,b,-.093,.339 if struct else -.008,z0+.0033,z0+pitch-.0033,'clay')
    bands=[]
    if middle:bands.append((d.z['L1']+2.302,.118))
    if top>26:
        bands.extend([(25.925,.109),(26.401,.134),(26.535,.059)])
    for z,h in bands:
        if z+h<=top+.001:
            p.block(u-w*.5-.036,u+w*.5+.036,-.138,.353 if struct and z<23.2 else .011,z,z+h,'cream')
    if struct:
        p.block(u-.208,u+.208,-.104,.35,bot,bot+.105,'stone')
    p.finish(0 if struct else None)

def cartouche(p,text,pt,height,material,angle=0,fontfile=None):
    """Extrude short letter outlines into the target piece, with no linked fonts in the library."""
    curve=bpy.data.curves.new('Letter','FONT')
    if fontfile:
        try:curve.font=bpy.data.fonts.load(fontfile,check_existing=True)
        except RuntimeError:return
    curve.body=text;curve.align_x='CENTER';curve.align_y='CENTER'
    curve.size=height;curve.extrude=.0015;curve.resolution_u=3
    o=bpy.data.objects.new('Letter',curve);bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    ev=o.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=ev.to_mesh()
    x,y,z=pt
    vs=[(x+v.co.x*cos(angle)-v.co.y*sin(angle),y-v.co.z,z+v.co.x*sin(angle)+v.co.y*cos(angle)) for v in mesh.vertices]
    fs=[tuple(poly.vertices)for poly in mesh.polygons]
    if fs:p.mesh(vs,fs,material)
    ev.to_mesh_clear();bpy.data.objects.remove(o,do_unlink=True);bpy.data.curves.remove(curve)
def plaque(d):
    at=(3.559,-1.872)
    h=d.z['L1']+2.812
    q=d.piece('lecture.medallion','plaque','out','PHOTO DESIGN',at=at)
    # White medallion, double blue rim, raised open-book motif and small English perimeter text.
    for off,r,m in [(0,.294,'blue'),(-.025,.282,'cream'),(-.031,.219,'blue'),(-.037,.21,'cream')]:
        q.rod((0,off,h),(0,off-.012 if off else -.025,h),r,m,52)
    for poly in [[(-.182,.003),(-.047,.151),(.038,.098),(.163,.145),(.104,.048),(-.051,.009),(-.14,-.057)],
                 [(-.176,-.066),(-.076,-.029),(.032,-.054),(.123,.045),(.184,.023),(.045,-.129),(-.087,-.101)]]:
        q.extrude([(a,h+b)for a,b in poly],-.055,-.046,'blue','xz')
    label='CENTRE FOR HISTORICAL ANTHROPOLOGY'
    for ch,ang in zip(label,seq(pi*1.036,-pi*.036,len(label)-1)):
        if ch!=' ':cartouche(q,ch,(.248*cos(ang),-.039,h+.248*sin(ang)),.036,'blue',ang-pi*.5)
    q.finish()
    q=d.piece('lecture.sign','plaque','out','PHOTO DESIGN',at=at)
    q.block(.991,1.178,-.141,-.031,h-1.137,h-.708,'brass')
    q.block(.999,1.17,-.15,-.14,h-1.128,h-.716,'dark')
    for i,ch in enumerate('讲学厅'):cartouche(q,ch,(1.083,-.154,h-.812-i*.116),.141,'brass',
                                          fontfile='C:/Windows/Fonts/simkai.ttf')
    q.finish()
    n=d.piece('civic.340','plaque','out','PHOTO CAD DESIGN',at=(.918,-3.71))
    n.block(-.137,.137,-.152,-.112,21.698,21.835,'blue')
    cartouche(n,'340',(0,-.153,21.766),.139,'cream');n.finish()

def iron_loop(p,cx,cy,cz,rx,rz,material='iron'):
    def point(a):return (cx+rx*cos(a),cy,cz+rz*sin(a))
    for a,b in zip(seq(0,2*pi,22),seq(0,2*pi,22)[1:]):p.rod(point(a),point(b),.009,material,6)

def portal(d,key,fr,x,width,iron=False):
    at,angle=fr;z=d.z['L1'];h=2.537 if iron else 2.441;head=2.092
    p=d.piece(key,'door','out','PHOTO DESIGN',at=at,ang=angle)
    lo=x-width/2;hi=x+width/2
    mat='iron' if iron else 'dark'
    for a in [lo,hi-.069]:
        p.block(a,a+.069,.047,.269,z,z+h,mat)
    for v in [head,h-.053]:
        p.block(lo+.069,hi-.069,.049,.256,z+v,z+v+.053,mat)
    p.block(lo+.07,hi-.07,.174,.192,z+head+.053,z+h-.053,'glazing')
    pitch=(width-.156)/7
    for t in range(7):
        u=lo+.078+(t+.5)*pitch
        p.rod((u-pitch*.46,.092,z+head+.053),(u-pitch*.46,.092,z+h-.053),.01,'iron',7)
        iron_loop(p,u,.089,z+(h+head)*.5,pitch*.48,(h-head-.11)*.49)
    stone_header(p,x,z+h,width,False)
    p.finish()
    # The photographed door is shut. Both independently hinged leaves are modelled open for visitors.
    for i in range(2):
        hinge=rotate_xy(at,angle,hi-.097 if i else lo+.097,.217)
        swung=d.piece(key+'.leaf.'+str(i),'door_leaf','out','PHOTO DESIGN',level='L1',at=hinge,ang=angle+pi/2)
        w=width/2-.106
        for u in [0,w-.057]:swung.block(u,u+.057,-.03,.03,z+.017,z+head-.005,mat)
        for v in [.017,head-.069]:swung.block(.057,w-.057,-.03,.03,z+v,z+v+.062,mat)
        if iron:
            for t in [.063,.623,1.221,1.791]:
                swung.block(.056,w-.056,-.019,.019,z+t,z+t+.033,'iron')
            for j,zz in enumerate([.356,.945,1.508,1.925]):
                r=.254 if j<3 else .086
                iron_loop(swung,w/2,0,z+zz,w*.366,r)
                for sign in [-1,1]:
                    u=w/2+sign*.094
                    def spiral(v):
                        rr=1-v/(2.5*pi);return u+.094*rr*cos(v),-.011,z+zz+sign*r*.67*rr*sin(v)
                    pts=seq(0,2.24*pi,22)
                    for l,g in zip(pts,pts[1:]):swung.rod(spiral(l),spiral(g),.0083,'iron',6)
                    swung.rod((u,-.006,z+zz-r*.99),(u,-.006,z+zz+r*.99),.009,'iron',7)
        else:
            swung.block(.057,w-.057,-.022,.022,z+.079,z+head-.069,'dark')
            for side in (-1,1):
                for a,b in [(.14,.928),(1.013,1.193),(1.269,1.916)]:
                    front=.036*side
                    for yy in [a,b-.03]:
                        swung.center(w/2,front,z+yy,w-.162,.03,.031,'wood')
                    for xx in [.096,w-.096]:swung.center(xx,front,z+a,.03,.03,b-a,'wood')
                iron_loop(swung,w/2,.036*side,z+.473,.068,.068,'wood')
        swung.rod((w-.043,-.089,z+1.019),(w-.043,.089,z+1.019),.018,'brass')
        for side in (-1,1):swung.rod((w-.038,.081*side,z+1.019),(w-.164,.081*side,z+1.019),.013,'brass')
        o=swung.finish();o['swivel_point_xyz']=d.world(*hinge,z);o['sweep_to_closed']=pi*.5 if i else -pi*.5
    d.portals.append(dict(id=key,kind='door',level='L1',center=d.world(*rotate_xy(at,angle,x,.16),z),
                            axis_rad=angle,width=width,clear_width=width-.254,height=head))
    return lo,hi,z,z+h
