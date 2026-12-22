"""The 1915 second dormitory. From the CAD G2/G break and southwest photographs, not a prebuilt school."""
from pathlib import Path
import sys,math,bpy
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'craft')]
from math import pi
from fabric import Site,read,seq,BASE
from joinery import jamb_panel,bond,vent,rain_pipe,partition,rotate_xy
from front340 import portal,sash,plaque,shaft,arch
from steps import slab,half_turn
from entry340 import entrances,plants
from tiles340 import turned_roof
from hall340 import lecture

def panel(d,key,frame,a,b,z1,z2,holes,render_bond=True,ext='mortar',st='PHOTO DESIGN'):
    p=d.piece(key,'wall','out',st,at=frame[0],ang=frame[1])
    jamb_panel(p,a,b,0,d.t,z1,z2,holes,ext)
    p.finish(-2 if key in ['S.front','S.upper','W.body','E.body','N.body','recess.face'] else None)
    q=d.piece(key+'.lime','return','in','DESIGN',at=frame[0],ang=frame[1])
    jamb_panel(q,a,b,d.t,d.t+.008,z1,z2,holes,'wall');q.finish()
    if render_bond:
        q=d.piece(key+'.brick','brick','out',st,at=frame[0],ang=frame[1])
        bond(q,d,a,b,z1,z2,holes,.077,.246,.012);q.finish()

def front(d):
    # Ground-floor G line in the CAD falls along the back wall of the three open bays.
    z=d.z['L1'];up=d.z['L2'];cap=d.b['plate']
    f=d.b['facades'];south=((0,-3.71),0.);inside=((0,-1.872),0.)
    g=[];h=[];inner=[];u=f['south']
    for j,x in enumerate(u):
        width=[1.091,.683,1.146,.695,1.061,.728,1.171,.728,1.031][j]
        bot=up+.793;ht=1.613 if j not in [2,6] else 1.621
        h.append([x-width*.5,x+width*.5,bot,bot+ht])
        sash(d,'S','S.upper.'+str(j),x,bot,width,ht,south,'PHOTO DESIGN',.957 if j==1 else 0,True)
        if j<4:
            bot=z+.785
            g.append([x-width*.5,x+width*.5,bot,bot+1.665])
            sash(d,'S','S.lower.'+str(j),x,bot,width,1.665,south,'PHOTO DESIGN')
    panel(d,'S.front',south,-8.41,-1.119,z,up-.2,g)
    panel(d,'S.upper',south,-8.41,8.41,up-.2,cap,h)
    # Secondary return and slender windows frame the actual lecture doorway behind the arch.
    inner.append(portal(d,'lecture.entry',inside,3.559,1.474))
    for i,x in enumerate([.064,1.786,5.332,7.235]):
        w=[.834,.746,.746,.817][i]
        inner.append([x-w/2,x+w/2,z+.832,z+2.467])
        sash(d,'S','porch.light.'+str(i),x,z+.832,w,1.635,inside,'PHOTO DESIGN')
    panel(d,'recess.face',inside,-1.463,8.41,z,up-.2,inner)
    panel(d,'recess.west',((-1.119,0),pi/2),-3.366,-1.872,z,up-.2,[],st='CAD DESIGN')
    for ix,x in enumerate([2.479,4.639]):
        shaft(d,'door.return.'+str(ix),x,z,up-.2,inside,False,.296,'PHOTO DESIGN',False)
    # Profiled front opening edges, set back from the uninterrupted upper storey.
    edges=[(-1.119,-.685),(.716,1.12),(5.999,6.405),(7.97,8.41)]
    for j,(a,b) in enumerate(edges):
        # Internal returns end at the west edge of the first full-depth arcade pier.
        shaft(d,'S.arch_leg.'+str(j),.5*(a+b),z,up-.2,south,True,b-a)
        shaft(d,'S.attached.'+str(j),.5*(a+b),up-.2,cap,south,False,b-a)
    for j,(a,b,r) in enumerate([(-.685,.716,.154),(1.12,5.999,.317),(6.405,7.97,.17)]):
        p=d.piece('S.arch.'+str(j),'arch','out','PHOTO CAD DESIGN',at=south[0])
        arch(p,a,b,22.326,r,j==1,True,up-.2);p.finish()
        d.portals.append(dict(id='S.arch.'+str(j),kind='arch',center=d.world((a+b)*.5,-3.57,z+1.43),
                              axis_rad=0,width=b-a,height=22.326-z+r))
    for i,x in enumerate([-8.201,-6.187]):shaft(d,'S.west_pier.'+str(i),x,z,cap,south)
    q=d.piece('S.arched_bands','voussoirs','out','PHOTO DESIGN',at=south[0])
    arch(q,-7.993,-6.395,22.327,.189,False,False)
    arch(q,-5.979,-1.119,22.327,.326,True,False)
    q.finish()
    p=d.piece('porch.ceiling','soffit','out','PHOTO CAD DESIGN')
    p.block(-1.119,8.066,-3.366,-1.872,up-.231,up-.2,'cream')
    p.rod((3.559,-2.648,up-.231),(3.559,-2.648,up-.297),.198,'cream',24)
    p.rod((3.559,-2.648,up-.297),(3.559,-2.648,up-.329),.164,'light',22)
    p.finish()
    # Shallow outlet box and narrow iron conduit on the long, blind arch, photograph 5.
    p=d.piece('front.conduit','conduit','out','PHOTO DESIGN',at=south[0])
    p.rod((-4.247,-.112,19.806),(-4.247,-.112,22.766),.037,'rust',12)
    for h in [20.57,21.388,22.131]:p.block(-4.295,-4.201,-.154,-.004,h,h+.028,'rust')
    p.block(-4.372,-4.124,-.168,-.04,22.537,22.838,'stone')
    p.block(-4.389,-4.107,-.192,-.03,22.838,22.855,'zinc');p.finish()
    p=d.piece('E.end_arch','arch','out','PHOTO DESIGN',at=(8.41,0),ang=pi/2)
    arch(p,-3.369,-1.872,22.327,.148,False,True,up-.2);p.finish()
    plaque(d)

def sidewalls(d):
    z=d.z['L1'];up=d.z['L2'];cap=d.b['plate'];fac=d.b['facades']
    west=((-8.41,0),-pi/2);east=((8.41,0),pi/2);north=((0,3.71),pi)
    west_voids=[portal(d,'west.iron',west,-2.283,1.318,True)]
    for i,y in enumerate(fac['west']):
        if i<2:
            w=1.064
            west_voids.append([-y-w/2,-y+w/2,z+.789,z+2.474])
            sash(d,'W','W.bottom.'+str(i),-y,z+.789,w,1.685,west,'PHOTO DESIGN')
        w=1.094
        west_voids.append([-y-w/2,-y+w/2,up+.803,up+2.422])
        sash(d,'W','W.top.'+str(i),-y,up+.803,w,1.619,west,'PHOTO DESIGN',0,True)
    panel(d,'W.body',west,-3.366,3.366,z,cap,west_voids)
    for i,u in enumerate([-3.493,-1.304,3.491]):
        shaft(d,'W.pier.'+str(i),u,z,cap,west,False,.409)
    # Lamp centered over the west wrought-iron grille.
    p=d.piece('W.lamp','luminaire','out','PHOTO DESIGN',at=west[0],ang=west[1])
    p.block(-2.351,-2.215,-.088,-.012,z+2.611,z+2.798,'iron')
    p.rod((-2.283,-.048,z+2.775),(-2.283,-.227,z+2.775),.019,'iron')
    p.rod((-2.283,-.222,z+2.779),(-2.283,-.222,z+2.703),.037,'iron',11,.122)
    p.rod((-2.283,-.222,z+2.703),(-2.283,-.222,z+2.535),.092,'light',11,.051)
    p.finish()
    low=[];high=[]
    for i,x in enumerate(fac['east']):
        w=[.808,.905,.837][i]
        low.append([x-w/2,x+w/2,z+.921,z+2.459])
        sash(d,'E','E.lecture.'+str(i),x,z+.921,w,1.538,east,'DESIGN')
    for i,x in enumerate([-2.291,-.062,2.285]):
        w=1.012
        high.append([x-w/2,x+w/2,up+.86,up+2.411])
        sash(d,'E','E.office.'+str(i),x,up+.86,w,1.551,east,'DESIGN',.931 if i==1 else 0)
    panel(d,'E.body',east,-1.528,3.366,z,up-.2,low,st='DESIGN')
    panel(d,'E.top',east,-3.366,3.366,up-.2,cap,high,st='DESIGN')
    for j,u in enumerate([-1.698,3.484]):shaft(d,'E.pier.'+str(j),u,z,cap,east,False,.334,'DESIGN')
    shaft(d,'E.front_upper',-3.501,up-.2,cap,east,False,.406,'DESIGN')
    # The north receives the side lobby and the upper study gallery's light.
    holes=[]
    for i,x in enumerate(fac['north']):
        w=[1.038,.684,1.159,.714,.958,.73,1.135,.707,1.014][i]
        for j,h in enumerate([z+.944,up+.928]):
            holes.append([-x-w/2,-x+w/2,h,h+1.5])
            sash(d,'N',f'N.{j}.{i}',-x,h,w,1.5,north,'DESIGN',.943 if (i,j)==(5,1) else 0)
    panel(d,'N.body',north,-8.41,8.41,z,cap,holes,st='DESIGN')
    for i,u in enumerate([-8.207,-6.113,-.919,.905,6.214,8.206]):
        shaft(d,'N.pier.'+str(i),u,z,cap,north,False,.393,'DESIGN')
    for i,x in enumerate([-4.427,4.441]):
        rain_pipe(d,'N.rain.'+str(i),*north,x,26.466,.866,.044)

def base(d):
    z=d.z['L1'];b=d.z['B1'];half=3.366
    for k,pt,angle,a,ov,axes in [
       ('W',(-8.41,0),-pi/2,half,3.71,[-.049,2.304]),
       ('E',(8.41,0),pi/2,half,3.71,[-1.014,1.097,2.687]),
       ('S',(0,-3.71),0,8.41,8.41,[-7.06,-3.561]),
       ('N',(0,3.71),pi,8.41,8.41,[-7.216,-3.557,-.027,3.524,7.03])]:
        gaps=[]
        for i,u in enumerate(axes):
            h=19.262 if k!='S' else 19.471
            width=.862 if k=='W' else .788
            high=max(d.terrain(*rotate_xy(pt,angle,u+du,-.111)) for du in seq(-width/2,width/2,8))
            h=max(h,high+.113);top=19.674
            assert top-h>.16
            gaps.append([u-width/2,u+width/2,h,top])
            vent(d,k+'.vent.'+str(i),pt,angle,u,h,width,top-h)
        panel(d,'base.'+k,(pt,angle),-a,a,b-.204,z,gaps,False,'base','ORAL PHOTO DESIGN')
        p=d.piece('ashlar.'+k,'plinth','out','PHOTO SITE DESIGN',at=pt,ang=angle)
        # Deep granite courses. Full-height stroke intervals are clipped at the true vents.
        from joinery import opening_intervals
        for j,(ta,tb) in enumerate([(18.621,18.94),(18.947,19.236),(19.243,19.54),(19.548,19.698)]):
            for low,hi in opening_intervals(-ov,ov,gaps,ta,tb):
                chain=seq(low,hi,max(1,round((hi-low)/(.912 if j%2 else 1.173))))
                for l,r in zip(chain,chain[1:]):
                    if r-l>.02:p.block(l+.003,r-.003,-.041,0,ta,tb,'ashlar')
        p.block(-ov,ov,-.091,0,19.707,19.897,'stone')
        p.block(-ov,ov,-.062,0,19.675,19.707,'flint')
        if k in ['N','S']:
            for q in [-8.21,8.21]:
                p.block(q-.227,q+.227,-.128,-.031,18.991,19.905,'stone')
        p.finish()

class TurnSouth:
    def __init__(self,d):self.d=d;self.z=d.z
    def piece(self,*args,**kwargs):return self.d.piece(*args,**kwargs,ang=pi)
def circulation(d):
    slab(d,'B1',-8.264,8.264,-3.564,3.564)
    # Clear the complete west return stair. In L1 also leave the recessed arcade free.
    for k,z in [('L1',19.908),('L2',23.362)]:
        p=d.piece('sole.'+k,'floor','out','DESIGN',level=k,walk='both')
        for u,v,s,t in [(-8.066,8.066,1.156,3.366),(-8.066,-8.013,-3.366,1.156),
                        (-4.76,-1.119,-3.366,1.156),(-1.119,8.066,-1.528 if k=='L1' else -3.366,1.156)]:
            p.block(u,v,s,t,z-.2,z-.037,'ceiling');p.block(u,v,s,t,z-.037,z,'floor')
        p.finish(4)
    # Recess return ties the 1F wall base to its floor rim.
    p=d.piece('arcade.wall_bearing','floor','out','DESIGN',level='L1',walk='both')
    p.block(-1.119,2.822,-1.872,-1.528,19.708,19.908,'base')
    p.block(4.296,8.066,-1.872,-1.528,19.708,19.908,'base');p.finish()
    primary,side=entrances(d)
    flipped=TurnSouth(d)
    for lower,upper in [('B1','L1'),('L1','L2')]:
        points=half_turn(flipped,lower,upper,6.3865,3.253,-1.156,1.941,3.366,11,'west')
        path=[(-x,-y,z) for x,y,z in points]
        lv=upper if lower=='L1' else lower
        if lower=='B1':path=path[::-1]
        d.path('side_to_'+lv,lv,[side[-1],(path[0][0],2.283,d.z['L1']),*path,(path[-1][0],2.283,d.z[lv])])
    for lv in ('B1','L1','L2'):
        partition(d,'stair.east',lv,(-4.691,-3.366),(-4.691,1.156),t=.138)
        d.room(lv,'stairs','西侧双跑梯与北廊','circulation',[-8.066,1.156,8.066,3.366])
    partition(d,'crossdoor','L1',(-4.691,1.156),(-4.691,3.366),[(.021,1.239,-1,True)],.138)
    d.path('west_to_speaker','L1',[(-6.456,2.283,d.z['L1']),(-5.647,2.283,d.z['L1']),(-4.642,2.283,d.z['L1']),(-3.127,2.283,d.z['L1'])])
    plants(d)

def build():
    BASE.update({'cream':(.81,'ebe6dc',.7,0),'rust':(.45,'733e31',.54,.27),
            'blue':(.421,'244a76',.46,.12),'humus':(.37,'493b2b',.96,0),
            'leaf1':(.498,'2b4d26',.638,0),'leaf2':(.546,'45652e',.591,0),
            'leaf3':(.571,'648547',.581,0),'margin':(.63,'849657',.52,0),'bark':(.46,'5d4028',.93,0)})
    d=Site(ROOT,{'tile':'366c5c','slate':'2d554b','glaze':'437768','ridge':'315d51','stone':'bcb2a3',
        'clay':'a95d40','fired':'9d5239','soldier':'96503b','ochre':'aa664d','old':'8c4a31','mortar':'735f53',
        'dark':'3e251e','wood':'573326','ashlar':'aea895','floor':'b59d80'})
    d.site_record=read(ROOT/'contacts_R172.json')
    front(d);sidewalls(d);base(d);circulation(d);turned_roof(d);lecture(d)
    for font in list(bpy.data.fonts):
        if font.filepath and 'simkai' in font.filepath.lower():bpy.data.fonts.remove(font,do_unlink=True)
    d.finish()
if __name__=='__main__':build()
