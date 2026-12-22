"""1930 sixth elementary building. Long east-rising slope, broad west exhibition room,
arched south fanlight, orthogonal return stair at the back of the side hall."""
import sys,math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'craft'),str(ROOT.parent/'east-red')]
from math import pi,cos,sin
from fabric import Site,seq
from joinery import door,wood_window,vent,fan_unit,rain_pipe,jamb_panel,bond,opening_intervals,rotate_xy,partition
from roofcraft import cloud_ridge,tile_lane,edge_support,vault
from steps import entrance,half_turn,slab
from rooms345 import editorial

def fanlight(d):
    z=d.z['L1'];t=d.t;a=1.835;at=(a,-d.y)
    h=z+2.48
    door(d,'front.door',(0,-d.y),0,a,z,1.79,2.48,t,1,True,True,'L1','dark',True,False)
    shoe=d.piece('threshold','threshold','out','DESIGN SITE',at=at,walk='both')
    shoe.block(-.895,.895,0,t,z-.197,z,'stone');shoe.finish(0)
    # A masonry semicircular segment, with each voussoir separately profiled and a recessed glazed fan.
    p=d.piece('fanlight.return','wall','out','DETAIL DESIGN',at=at)
    q=d.piece('fanlight.rays','window','out','DESIGN',at=at)
    divisions=seq(0,pi,24)
    def xy(k,w,dz):return (cos(k)*w,h+sin(k)*dz)
    for l,r in zip(divisions,divisions[1:]):
        xl,yl=xy(l,.895,.416);xr,yr=xy(r,.895,.416)
        p.extrude([(xr,yr),(xl,yl),(xl,h+.437),(xr,h+.437)],0,t,'mortar','xz')
        q.extrude([xy(l,.895,.416),xy(r,.895,.416),xy(r,.831,.36),xy(l,.831,.36)],
                .042,.166,'dark','xz')
        q.extrude([(0,h),xy(l,.831,.36),xy(r,.831,.36)],.099,.112,'glazing','xz')
    for j in range(15):
        a0=(j+.018)*pi/15;a1=(j+.982)*pi/15
        q.extrude([xy(a0,.895,.416),xy(a1,.895,.416),xy(a1,1.098,.556),xy(a0,1.098,.556)],
                  -.104 if j==7 else -.083,0,'stone' if j==7 else 'ashlar','xz')
    for k in seq(0,pi,8)[1:-1]:
        u,v=xy(k,.849,.372)
        q.rod((0,.092,h),(u,.092,v),.013,'dark',7)
    q.rod((0,.066,h),(0,.145,h),.078,'brass')
    q.block(-.885,.885,.039,.183,h-.016,h+.036,'dark')
    for side in (-1,1):
        x=side*.997
        q.center(x,-.042,z,.285,.109,.239,'flint')
        q.center(x,-.036,z+.239,.194,.098,2.092,'ashlar')
        q.center(x,-.051,z+2.331,.263,.114,.149,'stone')
        q.center(x,-.097,z+.286,.077,.034,2.014,'stone')
        # Projecting lamp sconce fixed to the front post.
        q.center(x,-.135,z+1.967,.14,.068,.209,'iron')
        q.rod((x,-.161,z+1.992),(x,-.359,z+2.077),.019,'iron')
        q.rod((x,-.363,z+2.109),(x,-.363,z+2.014),.047,'wood',12,.163)
        q.rod((x,-.363,z+2.014),(x,-.363,z+1.842),.082,'light',10,.064)
        q.rod((x,-.363,z+1.842),(x,-.363,z+1.815),.065,'brass')
    p.finish();q.finish()
    d.portals.append(dict(id='fanlight.rays',kind='window',center=d.world(a,-d.y+t/2,h+.16),
                     axis_rad=0,width=1.57,height=.351,sill_z=h))

def long_elevations(d):
    x,y,t=d.x,d.y,d.t;f=d.b['facades'];H=d.z
    limits={'south':[],'north':[],'east':[],'west':[]}
    frames={'south':((0,-y),0),'north':((0,y),pi),'west':((-x,0),-pi/2),'east':((x,0),pi/2)}
    def aperture(side,u,v,w,h):
        limits[side].append((u-w/2,u+w/2,v,v+h))
    fanlight(d)
    aperture('south',1.835,H['L1'],1.79,2.917)
    for j,u in enumerate(f['south']):
        wide=j in (0,3,7)
        for level,z in H.items():
            if level=='B1':
                if j>=6:continue
                high=max(d.terrain(u+dx,-y-.111) for dx in seq(-.49,.49,13))
                low=max(high+.188,13.412)
                w=.856
                if 15.326-low<.864:
                    vent(d,'south.stock.'+str(j),*frames['south'],u,low,w,15.326-low)
                else:wood_window(d,'south.stock.'+str(j),*frames['south'],u,low,w,15.326-low,
                               sashes=1,panes=(3,4),frame='wood',source='DETAIL DESIGN')
                aperture('south',u,low,w,15.326-low)
                continue
            if j==6 and level=='L1':continue
            w=[1.082,.983,.981,1.078,.938,.832,1.328,1.065,.941,.893,.766][j]
            h=1.641 if level=='L1' else 1.588;bot=z+(.894 if j<8 else 1.002)
            if level=='L1' and j in (9,10):bot=z+1.422;h=1.067
            aperture('south',u,bot,w,h)
            wood_window(d,'front.'+level+'.'+str(j),*frames['south'],u,bot,w,h,
                         sashes=2 if w>.977 else 1,panes=(2 if w>.977 else 3,5 if j in (7,8,9,10) else 6),
                         opened=.813 if (j,level) in ((0,'L1'),(2,'L2'),(7,'L2')) else 0,
                         source='DETAIL DESIGN',sill='ashlar',frame='wood')
    # Western end exposes part of B1. Split the five axes between north, mid gallery and south.
    for i,v in enumerate(f['west']):
        w=[.865,.862,1.099,.991,1.028][i]
        for level,z in H.items():
            bot=z+.899;h=1.647
            if level=='B1':
                bot=max(13.24,max(d.terrain(-x-.11,v+dy) for dy in seq(-w/2,w/2,11))+.214)
                h=14.978-bot
            elif i==2:
                bot=z+.786;h=1.793
            aperture('west',-v,bot,w,h)
            wood_window(d,'low.end.'+level+'.'+str(i),*frames['west'],-v,bot,w,h,
                 sashes=1 if i<2 else 2,panes=(3 if i<2 else 2,5),arch=level=='B1',
                 opened=.843 if level=='L2' and i==3 else 0,source='DETAIL DESIGN')
    # Upper rear window groups align with the transverse stair's bottom turn and east landing.
    for i,u in enumerate(f['north']):
        w=[1.063,.822,.922,1.084,.866,.841,1.036,1.047,1.322][i]
        for level,z in H.items():
            if i==8:
                if level=='L2':continue
                top=H['L1'] if level=='B1' else H['L2']
                bot=(z+top)*.5+.903;h=1.659
            elif i==7:
                if level=='B1':continue
                bot=z+.501;h=1.778
            elif level=='B1':
                bot=max(13.232,max(d.terrain(u+dx,y+.113) for dx in seq(-w/2,w/2,11))+.181)
                h=15.227-bot
            else:bot=z+.971;h=1.494
            aperture('north',-u,bot,w,h)
            wood_window(d,'rear.'+level+'.'+str(i),*frames['north'],-u,bot,w,h,
                     sashes=2 if w>1 else 1,panes=(2 if w>1 else 3,5),
                     arch=level=='B1' and i<5,source='DETAIL DESIGN',frame='wood')
    for i,v in enumerate(f['east']):
        w=[1.109,.906,.953,1.261][i]
        for level,z in H.items():
            if i==3:
                if level=='L2':continue
                bot=.5*(z+(H['L1'] if level=='B1' else H['L2']))+1.17;h=1.585
                if level=='B1':
                    top=bot+h;bot=max(bot,max(d.terrain(x+.137,v+dy)for dy in seq(-w/2,w/2,10))+.18)
                    h=top-bot
            elif level=='B1':continue
            elif level=='L1' and i<=1:bot=z+1.411;h=1.104
            else:bot=z+1.011;h=1.51
            aperture('east',v,bot,w,h)
            wood_window(d,'upper.end.'+level+'.'+str(i),*frames['east'],v,bot,w,h,
                     sashes=2 if w>1 else 1,panes=(2,5),frame='wood',source='DETAIL DESIGN')
    for k,(pt,ang) in frames.items():
        span=x if k in ('north','south') else y
        width=x if k in ('north','south') else y-t
        holes=limits[k]
        p=d.piece('body.'+k,'wall','out','BASE HIST DESIGN',at=pt,ang=ang)
        jamb_panel(p,-width,width,0,t,11.916,22.325,holes,'mortar')
        p.finish(0 if k=='east' else -2)
        p=d.piece('finish.'+k,'return','in','DESIGN',at=pt,ang=ang)
        jamb_panel(p,-width,width,t,t+.009,11.992,22.314,holes,'wall')
        p.finish()
        p=d.piece('field.'+k,'brick','out','DETAIL DESIGN',at=pt,ang=ang)
        bond(p,d,-span,span,12.33,22.195,holes,.078,.252)
        p.finish()
        p=d.piece('bands.'+k,'plinth','out','SITE DETAIL DESIGN',at=pt,ang=ang)
        for z0,z1,raise_m,tag in [(11.929,12.33,.045,'base'),(12.33,12.55,.034,'ashlar'),
            (15.492,15.535,.038,'fired'),(15.535,15.684,.051,'soldier'),(15.684,15.752,.078,'stone'),
            (18.887,18.961,.043,'soldier'),(18.961,19.013,.069,'ashlar'),
            (21.894,21.968,.039,'fired'),(21.968,22.077,.058,'soldier'),(22.077,22.168,.076,'wood')]:
            for v1,v2 in opening_intervals(-span,span,holes,z0,z1):
                p.block(v1,v2,-raise_m,0 if z0<12.33 else -.011,z0,z1,tag)
        p.finish()
    # Paired lights have a shallow stone crown tied back into the brick. Central piers remain clear.
    for j,(u,v) in enumerate([(-9.074,-6.247),(-5.567,-2.749),(-2.017,.563),(3.558,6.355),(6.846,9.183)]):
        for level,z in [('L1',15.81),('L2',19.095)]:
            p=d.piece(level+'.apron.'+str(j),'sill_band','out','DESIGN',at=(0,-y))
            top=z+(2.808 if j<3 else 2.851)
            p.block(u,v,-.071,-.016,top-.082,top,'soldier')
            p.slab(u-.033,v+.033,-.163,-.018,top,lambda x,v:top+.081+.106*v,'ashlar')
            for k in [u+.053,v-.053]:
                p.block(k-.049,k+.049,-.111,-.055,top-.144,top+.017,'ashlar')
            p.finish()
    for side,locs in [('south',[-9.49,-5.914,-2.414,3.226,6.611,9.478]),
                     ('west',[-4.446,-.819,4.445]),('east',[-4.44,1.491,4.44]),
                     ('north',[-9.46,-4.011,3.788,7.311,9.46])]:
        frame=frames[side]
        for j,u in enumerate(locs):
            p=d.piece(side+'.return.'+str(j),'pier','out','DETAIL DESIGN',at=frame[0],ang=frame[1])
            p.block(u-.123,u+.123,-.052,-.014,15.752,21.914,'mortar')
            for k in range(79):
                z=15.754+k*.078
                p.block(u-.123,u+.123,-.06,-.052,z+.004,z+.073,'fired' if k%4 else 'clay')
            p.block(u-.151,u+.151,-.079,-.021,15.752,15.914,'ashlar')
            p.block(u-.164,u+.164,-.084,-.015,21.827,21.914,'fired')
            p.block(u-.194,u+.194,-.101,-.014,21.914,21.97,'soldier')
            p.finish()
    for k,j in [('south',-5.99),('north',-3.875),('west',.986),('east',1.561)]:
        rain_pipe(d,k+'.cast.pipe',*frames[k],j,22.043,.814,.045)
    fan_unit(d,'west.compressor',*frames['west'],-3.512,19.298,.749)
    fan_unit(d,'rear.compressor',*frames['north'],2.652,19.284,.786)
    fan_unit(d,'east.compressor',*frames['east'],-3.297,19.31,.753)

def pavilion(d):
    # Each sloping face terminates on the same diagonal and ridge. No long gables.
    a=d.x+.819;b=d.y+.819;r=a-b
    def h(x,y):
        q=max(abs(y),abs(x)-r)/b
        return 23.801-1.562*q-.173*q*(1-q)+.126*(abs(x)/a)**9*(abs(y)/b)**7
    def layer(p,ring,th=.15):
        if sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(ring,ring[1:]+ring[:1]))<0:ring=ring[::-1]
        n=len(ring)
        points=[(x,y,h(x,y)+dz) for dz in [-th,0] for x,y in ring]
        faces=[list(range(n-1,-1,-1)),list(range(n,n*2))]+[[j,(j+1)%n,(j+1)%n+n,j+n] for j in range(n)]
        p.mesh(points,faces,'slate')
    p=d.piece('ceiling','ceiling','out','DESIGN')
    p.block(-d.x+d.t,d.x-d.t,-d.y+d.t,d.y-d.t,22.125,22.325,'ceiling');p.finish()
    v=seq(0,b,18)
    for sign in [-1,1]:
        p=d.piece('roof.slope.'+str(sign),'roof','out','PHOTO DESIGN')
        q=d.piece('roof.hip.'+str(sign),'roof','out','PHOTO DESIGN')
        for k,(u,w) in enumerate(zip(v,v[1:])):
            f=seq(-1,1,30)
            for m,n in zip(f,f[1:]):
                layer(p,[(m*(r+u),sign*u),(n*(r+u),sign*u),(n*(r+w),sign*w),(m*(r+w),sign*w)])
                ring=[(sign*(r+u),m*u),(sign*(r+u),n*u),(sign*(r+w),n*w),(sign*(r+w),m*w)]
                layer(q,ring[1:] if not k else ring)
        p.finish(0);q.finish(2)
        p=d.piece('tiles.main.'+str(sign),'roof_tile','out','PHOTO DESIGN')
        for j,x in enumerate(seq(-a+.075,a-.075,121)):
            start=max(0,abs(x)-r)
            points=[(x,sign*dist,h(x,dist)-.002) for dist in [start]+[l for l in v if l-start>.008]]
            tile_lane(p,points,(0,sign),'tile' if j%4 else 'ridge',.054,'glaze')
        p.finish()
        q=d.piece('tiles.ends.'+str(sign),'roof_tile','out','PHOTO DESIGN')
        for j,y in enumerate(seq(-b+.076,b-.076,63)):
            vv=[abs(y)]+[t for t in v if t-abs(y)>.008]
            points=[(sign*(r+u),y,h(r+u,y)-.002) for u in vv]
            tile_lane(q,points,(sign,0),'ridge' if j%3 else 'tile',.054,'glaze')
        q.finish()
        for k in (-1,1):
            p=d.piece(f'ridge.{k}.{sign}','ridge','out','PHOTO DESIGN')
            for u,w in zip(v,v[1:]):
                p.rod((sign*(r+u),k*u,h(r+u,u)+.037),(sign*(r+w),k*w,h(r+w,w)+.037),
                       .101,'ridge',12)
                p.rod((sign*(r+u),k*u,h(r+u,u)+.1),(sign*(r+w),k*w,h(r+w,w)+.1),
                       .049,'glaze',10)
            p.finish()
    cloud_ridge(d,'ridge.pavilion',-r,r,23.864,seq(-r,r,35),lambda x:.067*(x/r)**8,.158,'glaze')
    for side,at,ang,span,n in [('front',(0,-d.y),0,a,9),('rear',(0,d.y),pi,a,9),
                    ('low',(-d.x,0),-pi/2,b,4),('upper',(d.x,0),pi/2,b,4)]:
        p=d.piece('eaves.'+side,'eave','out','DETAIL DESIGN',at=at,ang=ang)
        points=seq(-span,span,32)
        def edge(x):return h(a,x) if span==b else h(x,b)
        for c,e in zip(points,points[1:]):
            p.beam((c,-.718,edge(c)-.129),(e,-.718,edge(e)-.129),.107,.173,'wood')
            p.rod((c,-.815,edge(c)-.166),(e,-.815,edge(e)-.166),.065,'zinc',12)
        for u in seq(-span+.753,span-.753,n*4):
            p.beam((u,-.055,22.253),(u,-.758,edge(u)-.159),.084,.123,'wood')
        p.finish()
        edge_support(d,'bracket.'+side,at,ang,.744,seq(-span+1.038,span-1.038,n),22.088,'DETAIL DESIGN')

class Across:
    """Rotate this building's single-flight components into the east wing at construction time."""
    def __init__(self,d):self.d=d;self.z=d.z
    def piece(self,*args,**kwargs):
        return self.d.piece(*args,**kwargs,ang=-pi/2)

def movement(d):
    ax=d.x-d.t;ay=d.y-d.t
    gap=d.b['stair'];w=gap['width'];cy=gap['center']
    assert abs(cy+w/2-ay)<1e-5
    slab(d,'B1',-d.x+.103,d.x-.103,-d.y+.102,d.y-.102)
    for lv in ('L1','L2'):
        z=d.z[lv];p=d.piece('sole.'+lv,'floor','out','DESIGN',level=lv,walk='both')
        for u,v,s,t in [(-ax,3.893,-ay,ay),(3.893,ax,-ay,cy-w*.5)]:
            p.block(u,v,s,t,z-.2,z-.033,'ceiling');p.block(u,v,s,t,z-.033,z,'floor')
        p.finish(6)
    walk=entrance(d);helper=Across(d)
    for lower,upper in [('B1','L1'),('L1','L2')]:
        path=half_turn(helper,lower,upper,-cy,w,3.893,6.948,ax,11,'east')
        path=[(v,-u,z) for u,v,z in path]
        goal=upper if lower=='L1' else 'B1'
        if goal=='B1':path=path[::-1]
        start=[walk[-1],(1.835,-.115,d.z['L1']),(2.634,-.115,d.z['L1']),(2.634,path[0][1],d.z['L1'])]
        d.path('across_to_'+goal,goal,[*start,*path,(2.634,path[-1][1],d.z[goal]),(2.634,-.115,d.z[goal])])
    for level in d.z:
        d.room(level,'hall','偏东门厅及横向梯间','circulation',[-4.11,-.911,ax,1.17])
        partition(d,'stair_south',level,(3.772,1.342),(ax,1.342))

def build():
    d=Site(ROOT,{'tile':'617b6d','slate':'587061','ridge':'6f8471','glaze':'45685e','clay':'a9624d',
              'soldier':'954f3e','old':'8e503e','wood':'483831','ashlar':'b9ada0','floor':'b29576'})
    movement(d);long_elevations(d);pavilion(d);editorial(d)
    d.finish()
if __name__=='__main__':build()
