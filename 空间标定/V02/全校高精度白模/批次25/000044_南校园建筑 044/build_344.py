"""1919 fifth dormitory. Grammar of the original south gallery and west slope is specific to 344."""
from pathlib import Path
import sys,math
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'craft'),str(ROOT.parent/'east-red')]
from math import pi
from fabric import seq,Site
from joinery import (door,wood_window,rotate_xy,vent,rain_pipe,fan_unit,jamb_panel,
                    opening_intervals,bond,partition)
from roofcraft import edge_support,cloud_ridge,vault,tile_lane,drip
from steps import entrance,slab,half_turn
from rooms344 import study

def fifth(d):
    x,y,t=d.x,d.y,d.t;f=d.b['facades'];lv=d.z
    south,north,west,east=((0,-y),0),((0,y),pi),((-x,0),-pi/2),((x,0),pi/2)
    openings={'S':[],'N':[],'W':[],'E':[]}
    # Seven axes in the gallery, replacing the third ground-floor light by the entry.
    for i,u in enumerate(f['south']):
        for level in ('L1','L2'):
            z=lv[level]
            if level=='L1' and i==2:
                door(d,'S.main',*south,u,z,1.788,2.608,t,1,True,True,'L1','wood')
                openings['S'].append([u-.894,u+.894,z,z+2.608]);continue
            w=[1.096,1.191,1.405,1.084,1.203,1.231,1.078][i];h=1.81 if level=='L2' else 1.78
            v=z+.804
            wood_window(d,'S.'+level+'.'+str(i),*south,u,v,w,h,
                 panes=(2,5),arch=level=='L1',sill='ashlar',frame='wood',
                 opened=.87 if (i,level) in [(1,'L1'),(4,'L2')] else 0,source='DETAIL DESIGN')
            openings['S'].append([u-w/2,u+w/2,v,v+h])
    # Calibrate exposed basement apertures to the ground at the actual outside sill.
    for i,u in enumerate([-6.984,-4.91,-2.35,-.105,2.069]):
        grade=max(d.terrain(*rotate_xy(*south,u+q,-.096)) for q in seq(-.42,.42,14))
        v=max(15.324,grade+.187)
        if v+.314>16.319:continue
        vent(d,'S.low.'+str(i),*south,u,v,.804,16.319-v)
        openings['S'].append([u-.402,u+.402,v,16.319])
    # A double-height southwest stair wall gives way to a separate flight window on the north.
    for i,u in enumerate(f['west']):
        for level,z in lv.items():
            w=[1.132,.772,1.019,.912][i]
            top=z+ (2.563 if level!='B1' else 2.621)
            sill=z+(.908 if i!=1 else 1.244)
            if level=='B1':
                grade=max(d.terrain(*rotate_xy(*west,-u+s,-.115)) for s in seq(-w/2,w/2,9))
                sill=max(grade+.171,z+1.104)
            if i==2:
                if level=='L2':continue
                upper='L1' if level=='B1' else 'L2'
                sill=(lv[upper]+z)*.5+.319;top=sill+1.694
            elif i==3:
                if level=='L2':continue
                upper='L1' if level=='B1' else 'L2'
                sill=(lv[upper]+z)*.5+.906;top=sill+1.781
            wood_window(d,'W.'+level+'.'+str(i),*west,-u,sill,w,top-sill,sashes=1 if w<1 else 2,
               panes=(2,5),sill='stone',arch=i==0 and level!='B1',opened=.926 if i==0 and level=='L1' else 0,
               source='DETAIL DESIGN')
            openings['W'].append([-u-w/2,-u+w/2,sill,top])
    for i,u in enumerate(f['north']):
        w=[1.374,.953,.912,.89,.94,1.043,.897,.766][i]
        for level,z in lv.items():
            top=z+2.611;bot=z+.892
            if i==0:
                if level=='L2':continue
                upper='L1' if level=='B1' else 'L2'
                bot=(lv[upper]+z)*.5+.942;top=bot+1.693
            elif level=='B1':
                grade=max(d.terrain(*rotate_xy(*north,-u+s,-.117)) for s in seq(-w/2,w/2,12))
                bot=max(grade+.205,z+1.008);top=16.211
            if top-bot<.482:continue
            wood_window(d,'N.'+level+'.'+str(i),*north,-u,bot,w,top-bot,
                    sashes=1 if w<.982 else 2,panes=(2 if w>.972 else 3,5 if level!='B1' else 4),
                    arch=level=='L1' and i>0,opened=.756 if level=='L2' and i==5 else 0,frame='wood',source='DETAIL DESIGN')
            openings['N'].append([-u-w/2,-u+w/2,bot,top])
    for i,u in enumerate(f['east']):
        for level,z in lv.items():
            w=[1.125,.974,.798,.824][i]
            top=z+2.535;bot=z+(.94 if level=='L1' or i==0 else 1.346)
            if level=='B1':
                grade=max(d.terrain(*rotate_xy(*east,u+s,-.103)) for s in seq(-w/2,w/2,9))
                bot=max(15.264,grade+.158);top=16.304
                if top-bot<.316:continue
                vent(d,'E.B1.'+str(i),*east,u,bot,w,top-bot)
            else:
                wood_window(d,'E.'+level+'.'+str(i),*east,u,bot,w,top-bot,sashes=2 if i==0 else 1,
                 panes=(2 if i==0 else 3,5),arch=i==0,frame='wood',source='DETAIL DESIGN')
            openings['E'].append([u-w/2,u+w/2,bot,top])
    for k,(pt,ang),width in [('S',south,x),('N',north,x),('W',west,y),('E',east,y)]:
        a=width if k in ('S','N') else width-t
        holes=openings[k];zbottom=13.35
        p=d.piece(k+'.masonry','wall','out','HIST BASE DESIGN',at=pt,ang=ang)
        jamb_panel(p,-a,a,0,t,zbottom,23.818,holes,'mortar')
        p.finish(-3)
        p=d.piece(k+'.interior','return','in','DESIGN',at=pt,ang=ang)
        jamb_panel(p,-a,a,t,t+.011,13.426,23.799,holes,'wall')
        p.finish()
        p=d.piece(k+'.bond','brick','out','DETAIL DESIGN',at=pt,ang=ang)
        bond(p,d,-width,width,16.69,23.606,holes,.0794,.255,.016)
        p.finish()
        # Individual rusticated stones come progressively out of soil on north and west.
        p=d.piece(k+'.stone','plinth','out','SITE DESIGN',at=pt,ang=ang)
        courses=seq(13.39,16.462,11)
        for j,(z0,z1) in enumerate(zip(courses,courses[1:])):
            for l,r in opening_intervals(-width,width,holes,z0,z1):
                half=.36*(j%2)
                cols=seq(-width-half,width+.36-half,max(3,int(width*2/.712)))
                if cols[-1]<width:cols.append(width)
                for a0,b0 in zip(cols,cols[1:]):
                    u=max(l,a0+.004);v=min(r,b0-.004)
                    if v-u>.018:p.block(u,v,-.035,0,z0+.005,z1-.005,'ashlar' if j%3 else 'flint')
            # At exposed window cut courses, return the sill and head reveals using the original openings.
            for left,right,bot,head in holes:
                if z0<bot<z1:p.block(left,right,-.034,0,z0+.003,bot,'ashlar')
                if z0<head<z1-.004:p.block(left,right,-.034,0,head,z1-.003,'ashlar')
        # Banded throat and two raised ledges with real reveals.
        for u,v,h,c,m in [(16.462,16.508,.059,'bottom','stone'),(16.508,16.634,.048,'top','ashlar'),
                     (16.634,16.69,.076,'lip','stone'),(20.099,20.146,.024,'belt','fired'),
                     (20.146,20.221,.034,'belt','soldier'),(23.46,23.539,.041,'eave','soldier'),
                     (23.539,23.64,.073,'eave','wood')]:
            for a0,b0 in opening_intervals(-width,width,holes,u,v):
                p.block(a0,b0,-h,-.005 if u>=16.69 else 0,u,v,m)
        p.finish()
    # Projecting masonry pilasters and cap stones at intervals set by the four elevations.
    for k,frm,axes in [('S',south,[-8.056,-5.992,-1.008,3.261,8.056]),
                       ('N',north,[-8.045,-4.56,1.301,4.943,8.053]),
                       ('E',east,[-4.398,.087,4.401]),('W',west,[-4.405,4.406])]:
        for i,u in enumerate(axes):
            p=d.piece(k+'.pilaster.'+str(i),'pier','out','DETAIL DESIGN',at=frm[0],ang=frm[1])
            p.block(u-.13,u+.13,-.072,-.016,16.69,23.41,'mortar')
            for j,(a,b) in enumerate(zip(seq(16.69,23.41,84),seq(16.69,23.41,84)[1:])):
                p.block(u-.128,u+.128,-.077,-.072,a+.003,b-.003,'fired' if j%3 else 'clay')
            p.block(u-.173,u+.173,-.092,-.017,16.69,16.856,'stone')
            p.block(u-.151,u+.151,-.087,-.016,23.37,23.439,'fired')
            p.block(u-.19,u+.19,-.108,-.016,23.439,23.505,'soldier')
            p.finish()
    fan_unit(d,'cond.east',*east,1.78,20.557,.778,'DETAIL DESIGN')
    fan_unit(d,'cond.north',*north,-3.37,20.477,.787,'DETAIL DESIGN')
    for k,frm,u in [('S',south,5.65),('W',west,2.397),('N',north,5.337),('E',east,-2.199)]:
        rain_pipe(d,'rain.'+k,*frm,u,23.476,.783,.045)
    p=d.piece('saddle','threshold','out','SITE DESIGN',walk='both')
    p.block(-3.244,-1.456,-y,-y+t,16.525,16.725,'stone')
    p.finish(6)

def canopy(d):
    # Two short projecting brick posts stand on the actual landing, outside the railing lines.
    f=d.b['entrance'];xc=f['axis'];z=d.z['L1'];y=-d.y
    for n,u in enumerate((xc-1.142,xc+1.142)):
        p=d.piece('porch.post.'+str(n),'column','out','DESIGN',at=(u,y-1.178))
        p.chamfer(-.14,.14,-.141,.141,z,z+.146,.023,'stone')
        p.center(0,0,z+.146,.237,.237,.083,'flint')
        p.center(0,0,z+.229,.21,.21,2.222,'mortar')
        for v in range(28):p.center(0,0,z+.23+v*.0792,.218,.218,.073,'clay' if v%3 else 'fired')
        p.center(0,0,z+2.451,.246,.246,.084,'soldier')
        p.center(0,0,z+2.535,.281,.281,.088,'stone')
        p.center(0,0,z+2.623,.166,.203,.162,'wood')
        p.finish(0)
    p=d.piece('porch.tie','canopy','out','DESIGN',at=(xc,y))
    p.block(-1.445,1.445,-1.268,-1.083,z+2.785,z+2.93,'wood')
    for u in [-1.142,1.142]:
        p.beam((u,-1.18,z+2.912),(u,.07,z+3.167),.121,.123,'wood')
        p.beam((u,-1.17,z+2.562),(u,-.582,z+3.045),.093,.102,'wood')
    def top(u,v):return z+3.232+v*.211+.044*abs(u/1.506)**5
    for l,r in zip(seq(-1.507,1.507,16),seq(-1.507,1.507,16)[1:]):
        p.slab(l,r,-1.593,-.016,lambda u,v:top(u,v)-.098,top,'slate')
    for u in seq(-1.481,1.481,20):
        vault(p,(u,-.016,top(u,-.016)),(u,-1.593,top(u,-1.593)),.043,'tile',7)
        drip(p,(u,-1.593,top(u,-1.593)),(0,-1),.052,'glaze')
    p.finish()
    p=d.piece('porch.light','luminaire','out','DESIGN')
    p.rod((xc,y-.666,z+3.015),(xc,y-.666,z+2.832),.024,'iron')
    p.rod((xc,y-.666,z+2.86),(xc,y-.666,z+2.787),.103,'brass',12,.154)
    p.rod((xc,y-.666,z+2.787),(xc,y-.666,z+2.658),.121,'light',12,.064)
    p.finish()

def short_gable(d):
    """The ridge stops at the two gable boards. Below them four closed lower trapezoids meet."""
    x=d.x+.783;y=d.y+.783;stop=6.286;hip=x-stop;split=y-hip
    def h(q):return 26.103-2.347*(q/y)-.22*(q/y)*(1-q/y)
    def tip(q,v):return .136*(q/x)**8*(v/y)**4
    def long(u,v):return h(abs(v))+tip(abs(u),abs(v))
    def side(u,v):return h(y-x+abs(u))+tip(abs(u),abs(v))
    def cover(p,ring,fn,mat='slate',th=.136):
        vs=[(u,v,fn(u,v)+dz) for dz in [-th,0] for u,v in ring]
        if sum(l[0]*r[1]-l[1]*r[0] for l,r in zip(ring,ring[1:]+ring[:1]))<0:
            vs=vs[:4][::-1]+vs[4:][::-1]
        from fabric import BOX
        p.mesh(vs,BOX,mat)
    p=d.piece('roof.lid','ceiling','out','DESIGN')
    p.block(-d.x+d.t,d.x-d.t,-d.y+d.t,d.y-d.t,d.b['plate']-.2,d.b['plate'],'ceiling')
    p.finish()
    # The eave frame rises with the corner tiles. A closed, mitred wall plate traces
    # both the interior and the exterior edge of each wall below the actual pan soffit.
    timber=d.piece('roof.bearing','wall','out','PHOTO DESIGN')
    from fabric import BOX
    def close_top(u,v):
        q=max(abs(v),y-x+abs(u))
        return h(q)+tip(abs(u),abs(v))-.122
    def bearing(ring):
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]+ring[:1]))<0:
            ring=ring[::-1]
        pts=[(u,v,d.b['plate']-.006) for u,v in ring]+[(u,v,close_top(u,v)) for u,v in ring]
        timber.mesh(pts,BOX,'wood')
    for sign in (-1,1):
        for k in (0,1):
            us=seq(-1,1,44 if k==0 else 30)
            for a,b in zip(us,us[1:]):
                points=[]
                for dep,f in [(-.046,a),(-.046,b),(d.t,b),(d.t,a)]:
                    xx=d.x-dep;yy=d.y-dep
                    points.append((xx*f,yy*sign) if k==0 else (xx*sign,yy*f))
                bearing(points)
    timber.finish()
    # Top gables run in the Y direction. Stepped raised margins close on each side.
    for s in [-1,1]:
        p=d.piece('roof.upper.end'+str(s),'gable','out','PHOTO DESIGN')
        vv=seq(-split,split,22)
        low=h(split)-.154
        for a,b in zip(vv,vv[1:]):
            ring=[(a,low),(b,low),(b,long(stop,b)-.127),(a,long(stop,a)-.127)]
            span=sorted([s*(stop-.19),s*stop])
            p.extrude(ring,*span,'clay','yz')
            p.beam((s*stop,a,long(stop,a)-.038),(s*stop,b,long(stop,b)-.038),.086,.151,'wood')
            p.rod((s*stop,a,long(stop,a)+.029),(s*stop,b,long(stop,b)+.029),.044,'glaze',9)
        p.beam((s*stop,-split,low+.031),(s*stop,split,low+.031),.11,.102,'dark')
        for u in (-.794,0,.794):
            p.beam((s*stop,u,low+.034),(s*stop,u,long(stop,u)-.061),.066,.075,'wood')
        p.finish()
    levels=seq(0,split,9)+seq(split,y,10)[1:]
    width=lambda v:max(stop,x-y+v)
    for s in [-1,1]:
        p=d.piece('roof.lower.fore'+str(s),'roof','out','AIR PHOTO DESIGN')
        for a,b in zip(levels,levels[1:]):
            for u,v in zip(seq(-1,1,32),seq(-1,1,32)[1:]):
                ring=[(u*width(a),s*a),(v*width(a),s*a),(v*width(b),s*b),(u*width(b),s*b)]
                cover(p,ring,long)
        p.finish(-1)
        p=d.piece('roof.long.tiles'+str(s),'roof_tile','out','PHOTO DESIGN')
        for i,u in enumerate(seq(-x+.083,x-.083,103)):
            first=0 if abs(u)<stop else y-x+abs(u)
            pts=[(u,s*k,long(u,k)-.004) for k in [first]+[v for v in levels if v>first+.009]]
            tile_lane(p,pts,(0,s),'tile' if i%4 else 'ridge',.055,'glaze')
        p.finish()
        p=d.piece('roof.lower.end'+str(s),'roof','out','PHOTO DESIGN')
        aa=seq(stop,x,10)
        for a,b in zip(aa,aa[1:]):
            for u,v in zip(seq(-1,1,18),seq(-1,1,18)[1:]):
                ring=[(s*a,u*(y-x+a)),(s*a,v*(y-x+a)),(s*b,v*(y-x+b)),(s*b,u*(y-x+b))]
                cover(p,ring,side)
        p.finish()
        p=d.piece('roof.end.tiles'+str(s),'roof_tile','out','PHOTO DESIGN')
        for i,v in enumerate(seq(-y+.082,y-.082,62)):
            first=max(stop,x-y+abs(v))
            pts=[(s*u,v,side(u,v)-.003) for u in [first]+[z for z in aa if z>first+.009]]
            tile_lane(p,pts,(s,0),'tile' if i%3 else 'ridge',.053,'glaze')
        p.finish()
        for ss in [-1,1]:
            p=d.piece(f'hip.{s}.{ss}','ridge','out','PHOTO DESIGN')
            for a,b in zip(aa,aa[1:]):
                pts=[(s*u,ss*(y-x+u),side(u,y-x+u)+.051) for u in (a,b)]
                p.rod(*pts,.096,'glaze',11)
            p.finish()
    cloud_ridge(d,'roof.main',-stop,stop,26.124,seq(-stop,stop,46),lambda v:.112*(v/stop)**8,.132,'glaze')
    for name,pos,ang,half in [('west',(-d.x,0),-pi/2,y),('east',(d.x,0),pi/2,y),
                              ('front',(0,-d.y),0,x),('back',(0,d.y),pi,x)]:
        p=d.piece('eaves.'+name,'eave','out','PHOTO DESIGN',at=pos,ang=ang)
        v=seq(-half,half,26)
        def edge(u):return h(y)+.136*(u/half)**(4 if half==y else 8)
        for a,b in zip(v,v[1:]):
            p.beam((a,-.691,edge(a)-.151),(b,-.691,edge(b)-.151),.116,.188,'wood')
            p.rod((a,-.783,edge(a)-.204),(b,-.783,edge(b)-.204),.061,'zinc',10)
        for u in seq(-half+.41,half-.41,round((2*half-.82)/.545)):
            p.beam((u,-.047,23.747),(u,-.727,edge(u)-.166),.088,.108,'wood')
        p.finish()
        edge_support(d,'eaves.'+name+'.onwall',pos,ang,.699,seq(-half+1.15,half-1.15,4 if half==y else 8),23.577,'PHOTO DESIGN')

def structure(d):
    x,y=d.x-d.t,d.y-d.t;z=d.z
    config=d.b['stair'];cx=config['center'];rw=config['width']*.5
    slab(d,'B1',-d.x+.152,d.x-.152,-d.y+.152,d.y-.152)
    for level in ('L1','L2'):
        slab(d,level,-x,x,-y,y,(cx-rw,cx+rw,-.975,y))
    walk=entrance(d)
    b1=half_turn(d,'B1','L1',cx,2*rw,-.975,2.33,y,11,'east')
    l2=half_turn(d,'L1','L2',cx,2*rw,-.975,2.33,y,11,'east')
    start=[walk[-1],(-2.35,-3.212,z['L1'])]
    for k,path in [('B1',b1[::-1]),('L2',l2)]:
        d.path('gallery_to_'+k,k,[*start,(path[0][0],-3.212,z['L1']),*path,(path[-1][0],-3.212,z[k])])
    for lv in z:
        partition(d,'stair.panel',lv,(cx+rw+.065,-2.106),(cx+rw+.065,y))
        d.room(lv,'landing','西梯及南侧明廊','circulation',[-x,-y,x,-2.236])

def build():
    d=Site(ROOT,{'clay':'ad674c','fired':'a75b47','ochre':'b97457','tile':'738379','slate':'66766b',
             'glaze':'42645b','ridge':'566e61','flint':'938678','ashlar':'b1a495','wood':'4a3b30'})
    structure(d);fifth(d);short_gable(d);canopy(d);study(d)
    d.finish()
if __name__=='__main__':build()
