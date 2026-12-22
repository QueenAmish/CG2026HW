"""Individual facade and interior elements. Every opening and axis is specified by the house."""
from math import sqrt,cos,sin,pi
from fabric import orient,seq
from tubework import sweep,fitting

def jamb_panel(part,x1,x2,y1,y2,z1,z2,voids,mat):
    """Lay a wall between actual, non-overlapping clearance rectangles."""
    xs=sorted(set([x1,x2]+[v[i] for v in voids for i in (0,1)]))
    for a,b in zip(xs,xs[1:]):
        if b-a<1e-6:continue
        cursor=z1
        for bot,top in sorted((bottom,upper) for left,right,bottom,upper in voids if left<(a+b)*.5<right):
            assert bot>=cursor-.00001 and z2>=top-.00001,(part.key,bot,cursor,z2,top)
            if bot>cursor+1e-5:part.block(a,b,y1,y2,cursor,bot,mat)
            cursor=top
        if z2>cursor+.00001:part.block(a,b,y1,y2,cursor,z2,mat)
    return part

def opening_intervals(lo,hi,voids,bt,tp):
    gaps=[(lo,hi)]
    for a,b,c,d in voids:
        if d<=bt or c>=tp:continue
        new=[]
        for x,y in gaps:
            if y<=a or x>=b:new.append((x,y))
            else:
                if a-x>.0001:new.append((x,a))
                if y-b>.0001:new.append((b,y))
        gaps=new
    return gaps

def bond(p,d,left,right,z0,z1,voids,pitch=.078,unit=.247,out=.014,warm=0):
    """Staggered individual brick faces. No rows behind the voids or above a cut gable."""
    tint=['clay']*7+['fired']*3+['ochre']*2+['old']
    z=z0;row=0
    while z+.021<z1:
        t=min(z1,z+pitch)-.0032
        a=left(t) if callable(left) else left;b=right(t) if callable(right) else right
        if b<=a:break
        offset=row%2*unit*.5
        for lo,hi in opening_intervals(a,b,voids,z,t):
            x=a-offset+int((lo-a+offset)//unit)*unit
            while x<hi:
                c=max(x+.004,lo);e=min(x+unit-.004,hi)
                if e-c>.013:
                    front=-out+d.rng.uniform(-.0008,.0008)
                    p.block(c,e,front,0,z+.0032,t,d.rng.choice(tint))
                x+=unit
        z+=pitch;row+=1

def rotate_xy(at,ang,x,y):
    c,s=orient(ang)
    return at[0]+x*c-y*s,at[1]+x*s+y*c

def brick_cap(p,x,w,top,arch,depth=.048):
    a=x-w/2-.082;b=x+w/2+.082
    n=max(7,round((b-a)/.088));pw=(b-a)/n
    for i in range(n):
        v=a+i*pw+.003
        p.block(v,v+pw-.006,-depth,0,top,top+.164,'soldier' if (i%4) else 'fired')
    if arch:
        span=w/2+.153;rise=span*.16
        def curve(t):return top+.275+rise*(1-t*t)
        n=13 if w>1 else 11
        for j in range(n):
            f=(j+.04)/n*2-1;g=(j+.96)/n*2-1
            shape=[(x+f*span,curve(f)),(x+g*span,curve(g)),
                   (x+g*(span+.059),curve(g)+.124),(x+f*(span+.059),curve(f)+.124)]
            p.extrude(shape,-depth-.004,-.011,'soldier' if j%2 else 'clay','xz')

def leaf(p,w,z,h,m,panes=(2,6),depth=.048):
    rail=.039
    p.block(0,rail,-depth/2,depth/2,z,z+h,m)
    p.block(w-rail,w,-depth/2,depth/2,z,z+h,m)
    for zz in [z,z+h-.046]:p.block(rail,w-rail,-depth/2,depth/2,zz,zz+.046,m)
    p.block(rail,w-rail,-.004,.004,z+.046,z+h-.046,'glazing')
    a,b=panes
    for u in seq(rail,w-rail,a)[1:-1]:
        p.block(u-.009,u+.009,-.016,.016,z+.046,z+h-.046,m)
    for v in seq(z+.046,z+h-.046,b)[1:-1]:
        p.block(rail,w-rail,-.017,.017,v-.012,v+.012,m)
    return p

def wood_window(d,key,at,angle,x,z,w,h,*,sashes=2,panes=(2,6),arch=False,opened=0,source='DESIGN',sill='stone',frame='dark',header=True,why='inferred'):
    p=d.piece(key,'window','out',source,at=at,ang=angle,why=why)
    a=x-w/2;b=x+w/2;t=z+h;ext=.115
    p.block(a-.092,b+.092,-.102,.007,z-.108,z-.025,sill)
    p.block(a-.074,b+.074,-.085,.001,z-.133,z-.108,'flint')
    p.slab(a,b,-.103,d.t*.91,z-.026,lambda u,y:z+min(.011,y*.075),sill)
    for side in [a,b-.059]:
        p.block(side,side+.059,ext-.05,ext+.058,z+.009,t,frame)
    for y in [z+.01,t-.066]:p.block(a+.059,b-.059,ext-.053,ext+.056,y,y+.056,frame)
    gap=.033;wid=(w-.118-(sashes-1)*gap)/sashes
    for i in range(sashes):
        u=a+.059+i*(wid+gap)
        if i:p.block(u-gap,u,ext-.031,ext+.041,z+.066,t-.066,frame)
        angle_i=angle
        # A single hinged light may be swung out, with its own editable origin.
        if opened and i==0:angle_i=angle-opened
        pt=rotate_xy(at,angle,u+.001,ext-.002)
        swing=d.piece(key+'.s'+str(i+1),'casement','out',source,at=pt,ang=angle_i,why=why)
        leaf(swing,wid-.002,z+.067,h-.134,frame,panes)
        for hh in [.20,h-.26]:
            swing.rod((.002,-.021,z+hh),(.002,-.021,z+hh+.056),.011,'brass',8)
        swing.block(wid-.046,wid-.028,.022,.046,z+h*.47,z+h*.47+.076,'brass')
        swing.finish()
    if header:brick_cap(p,x,w,t,arch)
    p.finish()
    d.portals.append(dict(id=key,kind='window',center=d.world(*rotate_xy(at,angle,x,d.t/2),z+h/2),
        axis_rad=angle,width=w,height=h,sill_z=z,open_rad=opened))

def vent(d,key,at,ang,x,z,w,h):
    p=d.piece(key,'vent','out','ORAL DESIGN',at=at,ang=ang)
    a=x-w/2;b=x+w/2
    p.block(a-.052,b+.052,-.064,.1,z-.061,z,'ashlar')
    for t in [a,b-.052]:p.block(t,t+.052,.063,.143,z,z+h,'wood')
    for s in [z,z+h-.039]:p.block(a+.052,b-.052,.063,.14,s,s+.039,'wood')
    p.block(a+.052,b-.052,.145,.159,z+.039,z+h-.039,'glazing')
    n=max(3,int((h-.08)/.074))
    for j in range(n):
        q=z+.038+(h-.076)*j/n
        p.extrude([(.048,q),(.137,q+.033),(.137,q+.046),(.048,q+.013)],a+.052,b-.052,'wood','yz')
    for u in seq(a+.058,b-.058,max(3,int(w/.113))):p.rod((u,.011,z),(u,.011,z+h),.009,'iron',7)
    brick_cap(p,x,w,z+h,False,.032)
    p.finish()

def door(d,key,at,angle,x,sz,w,h,thick,side=1,double=False,external=False,level='L1',wood='wood',glazed=True,header=True,right_hinge=False,source='DESIGN'):
    """Frame, clear transom, latch and individually swung leaves. side is local +/-Y."""
    zone='out' if external else 'in'
    p=d.piece(key,'door','out' if external else 'in',source,level=level,at=at,ang=angle)
    a=x-w/2;b=x+w/2;t=sz+h;zz=sz+min(h-.169,2.24 if external else 2.106)
    jamb=.082 if external else .053
    for u in [a,b-jamb]:
        p.block(u,u+jamb,.008,thick-.008,sz,t,wood)
        for v in [-.024,thick]:p.block(u-.026,u+jamb+.026,v,v+.024,sz,t+.044,wood)
    for v in [-.026,thick]:p.block(a-.044,b+.044,v,v+.026,t,t+.062,wood)
    p.block(a+jamb,b-jamb,.012,thick-.012,t-.054,t,wood)
    p.block(a+jamb,b-jamb,.008,thick-.008,zz,zz+.06,wood)
    p.block(a+jamb,b-jamb,thick*.5-.006,thick*.5+.006,zz+.06,t-.054,'glazing')
    for v in seq(a+jamb,b-jamb,5 if double else 3)[1:-1]:
        p.block(v-.015,v+.015,thick/2-.021,thick/2+.021,zz+.06,t-.054,wood)
    if external and header:
        brick_cap(p,x,w,t,True,.06)
        p.block(a-.088,b+.088,-.082,0,t+.18,t+.227,'stone')
    p.finish()
    width=(w-2*jamb)/(2 if double else 1)-.035
    for k in range(2 if double else 1):
        is_right=(bool(k) if double else right_hinge)
        u=(b-jamb-.028 if is_right else a+jamb+.028)
        v=(thick-.018 if side>0 else .018)
        hinge=rotate_xy(at,angle,u,v)
        obj=d.piece(key+'.s'+str(k+1),'door_leaf',zone,source,level=level,at=hinge,ang=angle+side*pi*.5)
        for zoff in (.214,.989,1.888):
            obj.rod((0,0,sz+zoff),(0,0,sz+zoff+.101),.029,'bronze',12)
        for i in [0,width-.076]:obj.block(i,i+.076,-.026,.026,sz+.015,zz-.011,wood)
        for y,h0 in [(.015,.146),(.78,.103),(zz-sz-.108,.097)]:
            obj.block(.076,width-.076,-.026,.026,sz+y,sz+y+h0,wood)
        obj.block(.076,width-.076,-.012,.012,sz+.161,sz+.78, 'oak' if not external else wood)
        obj.block(.076,width-.076,-.009,.009,sz+.883,zz-.108,'glazing' if glazed else 'oak')
        if glazed:
            obj.block(width/2-.012,width/2+.012,-.014,.014,sz+.883,zz-.108,wood)
            for h0 in seq(sz+.883,zz-.108,4)[1:-1]:
                obj.block(.076,width-.076,-.015,.015,h0-.012,h0+.012,wood)
        obj.rod((width-.068,-.079,sz+.992),(width-.068,.079,sz+.992),.015,'brass')
        for vv in [-.072,.072]:
            obj.rod((width-.167,vv,sz+.992),(width-.066,vv,sz+.992),.013,'brass')
            obj.block(.018,width-.018,vv*.39-.002,vv*.39+.002,sz+.034,sz+.09,'brass')
        saved=obj.finish()
        saved['swivel_point_xyz']=d.world(*hinge,sz)
        saved['sweep_to_closed']=(side if is_right else -side)*pi*.5
    d.portals.append(dict(id=key,kind='door',level=level,center=d.world(*rotate_xy(at,angle,x,thick/2),sz),
        axis_rad=angle,width=w,clear_width=w-2*jamb-(.11 if double else .055),height=zz-sz))

def partition(d,key,lv,start,end,holes=(),t=.13):
    """One calibrated straight interior wall with its independently specified doors.
    Holes contain distance from wall centre in metres, full opening, swing side, glazed.
    """
    z=d.z[lv];top=d.ceiling[lv]
    angle=math_atan(end[1]-start[1],end[0]-start[0])
    length=math_dist(start,end)
    at=rotate_xy(((start[0]+end[0])/2,(start[1]+end[1])/2),angle,0,-t*.5)
    p=d.piece(lv+'.wall.'+key,'partition','in','DESIGN',level=lv,at=at,ang=angle)
    hh=min(top-z-.085,2.465)
    gaps=[(x-w*.5,x+w*.5,z,z+hh) for x,w,*_ in holes]
    jamb_panel(p,-length/2,length/2,0,t,z,top,gaps,'wall')
    for a,b in opening_intervals(-length/2,length/2,gaps,z,z+.1):
        for v in [-.014,t]:p.block(a,b,v,v+.014,z,z+.102,'flint')
    p.finish()
    for i,(x,w,side,glass) in enumerate(holes):
        door(d,lv+'.door.'+key+'.'+str(i+1),at,angle,x,z,w,hh,t,side,False,False,lv,'oak',glass,
             right_hinge=(key=='300.corridor' and i==1))

from math import atan2 as math_atan,dist as math_dist

def fan_unit(d,key,at,angle,x,z,w=.83,source='DESIGN'):
    p=d.piece(key,'condenser','out',source,at=at,ang=angle)
    # Twin brackets transfer the weight of the condenser to the masonry.
    for u in [x-w*.37,x+w*.37]:
        p.block(u-.023,u+.023,-.412,-.024,z-.042,z,'zinc')
        p.block(u-.024,u+.024,-.04,0,z-.24,z+.18,'zinc')
        p.beam((u,-.03,z-.22),(u,-.315,z-.03),.034,.034,'zinc')
    p.chamfer(x-w*.5,x+w*.5,-.383,-.055,z,z+.554,.026,'ceramic')
    cx=x-.066
    p.rod((cx,-.386,z+.277),(cx,-.401,z+.277),.225,'iron',26)
    p.rod((cx,-.401,z+.277),(cx,-.416,z+.277),.057,'zinc',12)
    for i in range(-10,11):
        o=.02*i;e=sqrt(.219*.219-o*o)
        p.rod((cx+o,-.416,z+.277-e),(cx+o,-.416,z+.277+e),.0042,'zinc',6)
    for i in range(-5,6):
        o=.039*i;e=sqrt(.219*.219-o*o)
        p.rod((cx-e,-.421,z+.277+o),(cx+e,-.421,z+.277+o),.0037,'zinc',6)
    p.block(x+w*.30,x+w*.44,-.392,-.383,z+.403,z+.462,'book2')
    sweep(p,'condenser.pipe',[(x+w*.467,-.15,z+.12),(x+w*.61,-.084,z+.12),
         (x+w*.61,-.084,z+.67),(x+w*.61,.018,z+.70)],.021,'board',n=16,bend=.036)
    p.finish()

def rain_pipe(d,key,at,ang,x,top,horizontal=.42,r=.048):
    p=d.piece(key,'downpipe','out','DESIGN SITE',at=at,ang=ang)
    xx,yy=rotate_xy(at,ang,x,-.114);z=d.terrain(xx,yy)
    path=[(x,-horizontal,top),(x,-horizontal,top-.145),(x,-.107,top-.434),(x,-.107,z+.24),(x,-.23,z+.137)]
    path[0]=(x,-horizontal,top+.082)
    sweep(p,'downpipe',path,r,'zinc',n=18,bend=.083)
    for i in seq(z+.42,top-.635,max(2,int((top-z)/1.44))):
        p.rod((x,-.107,i),(x,-.107,i+.038),r+.01,'iron',12)
        p.block(x-.025,x+.025,-.075,0,i,i+.038,'iron')
    p.finish()
