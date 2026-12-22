"""Measured placement frame and load path specific to no. 537."""
import sys
from pathlib import Path
ROOT=Path(__file__).parent.resolve()
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'craft')]
from math import pi,cos,sin,sqrt,atan2
import numpy as np
from fabric import Site,BASE,seq,read,BOX
from joinery import jamb_panel,bond,opening_intervals,rotate_xy,door,wood_window,partition
from tubework import sweep,fitting,spindle
from steps import foundation,half_turn,handrail
X=23.1;M=14.10;Y=6.50+(676.58-4*X*6.50)/(4*M);S=6.50
T=.392;W=.145
Z0=15.318;F=18.676;F2=22.316;F3=25.676;A=28.956
LVS=['B1','L1','L2','L3','ATT']
STAIR=11.226;WIDTH=3.42;YS=1.529;YM=5.748;YB=Y-T
LIP=1.375;HW=1.335
def create():
    BASE.update({'purple':(.46,'474574',.36,.03),'jade':(.564,'306a5f',.36,.03),
      'cobalt':(.46,'355688',.33,0),'gold':(.619,'c5a359',.32,.61),'bronze':(.42,'765032',.48,.55),
      'cream':(.823,'f1e7d4',.78,0),'leather':(.378,'2e2523',.52,0),'blackwood':(.411,'332125',.53,0),
      'pale':(.817,'ebdfcc',.8,0),'ink':(.332,'26272e',.65,0),'marble':(.805,'e6e5da',.34,0),
      'red':(.498,'863934',.69,0),'foam':(.307,'23211c',.827,0),'green':(.396,'314b42',.74,0),
      'china':(.851,'e2e7ed',.53,0),'skirt':(.494,'513830',.8,0),'tileblack':(.383,'312e2f',.54,0)})
    d=Site(ROOT,{'slate':'4b6150','tile':'4a7860','ridge':'294e48','glaze':'347464',
       'clay':'a6624e','fired':'975440','old':'935244','ochre':'af6957','soldier':'853b32',
       'mortar':'886855','floor':'af9176','stone':'b9b29f','ashlar':'96928a','base':'655d59'})
    d.ceiling={lv:d.z[lv2]-.164 for lv,lv2 in zip(LVS,LVS[1:])};d.ceiling['ATT']=31.20
    return d
def slabs(d):
    for i,lv in enumerate(LVS):
        h=d.z[lv];p=d.piece('sole.'+lv,'floor','out','CAD HIST DESIGN',level=lv,walk='both')
        def block(a,b,c,e):
            p.block(a,b,c,e,h-.164,h-.024,'ceiling')
            if lv=='L1' and a==-M and b==M and e==YS:
                # Real checkered finish in the 107 suite, with the dressing under partitions.
                p.block(a,b,c,-1.51,h-.024,h-.013,'mortar')
                xs=seq(-M,M,78);ys=seq(c,-1.51,18)
                for k,(u,v) in enumerate(zip(xs,xs[1:])):
                    for j,(l,r)in enumerate(zip(ys,ys[1:])):
                        p.block(u,v,l,r,h-.013,h,'marble' if u<-11 or u>-.6 or (j+k)%2 else 'tileblack')
                p.block(a,b,-1.51,e,h-.024,h,'floor')
            else:p.block(a,b,c,e,h-.024,h,'floor')
        block(-X,-M,-S,S);block(M,X,-S,S)
        if lv=='B1':block(-M,M,-Y,Y)
        else:
            block(-M,M,-Y,YS)
            block(-M,-STAIR-WIDTH/2,YS,Y);block(STAIR+WIDTH/2,M,YS,Y)
            block(-STAIR+WIDTH/2,STAIR-WIDTH/2,YS,Y)
            for x in (-STAIR,STAIR):
                if lv=='L1':
                    block(x-WIDTH/2,x-.787,YB,Y);block(x+.787,x+WIDTH/2,YB,Y)
                    p.block(x-.787,x+.787,YB,Y,17.508,17.672,'stone')
                else:block(x-WIDTH/2,x+WIDTH/2,YB,Y)
        p.finish(-2)
    p=d.piece('foot.special','plinth','out','HIST SITE DESIGN')
    for a,b,c,e in [(-X,-M,-S,S),(-M,M,-Y,Y),(M,X,-S,S)]:
        p.block(a,b,c,e,Z0-.522,Z0-.164,'base')
    p.finish(2)
def flights(d):
    from fabric import write
    spurs=[]
    for s in [-1,1]:
        x=s*STAIR;d.scope='West.' if s<0 else 'East.'
        # At the two lower outer doors the plate must bridge to real grade without
        # colliding with the swinging leaves. Preserve the main entrance control lines.
        depth=.47;w=.94
        z=17.672
        grade=[d.terrain(x+u,Y+depth)for u in seq(-w,w,9)]
        top=z-.119 if min(grade)<17.48 else z
        p=d.piece('landing.stone','stair','out','SITE NORTH DESIGN',level='B1',walk='both')
        foundation(p,d,x-w,x+w,Y,Y+depth,lambda x,y:top-.049,'ashlar')
        p.block(x-w,x+w,Y,Y+depth,top-.049,top,'stone');p.finish()
        spurs.append({'type':'Feature','geometry':{'type':'Polygon','coordinates':[[d.world(x+u,Y+v,top)[:2]
             for u,v in [(-w,0),(w,0),(w,depth),(-w,depth),(-w,0)]]]},
             'properties':dict(code='000014',corner='NW'if s<0 else 'NE',threshold_xyz=d.world(x,Y,z),
                     tread_xyz=d.world(x,Y+depth,top),grade_9_m=grade,state='inferred')})
        for i,(lv,upper) in enumerate(zip(LVS,LVS[1:])):
            run=half_turn(d,lv,upper,x,WIDTH,YS,YM,YB,[14,11,10,10][i],'west' if s<0 else 'east')
            # Stair paths form an unbroken chain off the longitudinal hall.
            d.path(f'{lv}-{upper}.{s}',upper,[(run[0][0],0,d.z[lv]),*run,(run[-1][0],0,d.z[upper])],.255)
        d.scope=''
        for i,lv in enumerate(LVS[:-1]):
            p=d.piece(f'{lv}.stair.cheeks.{s}','partition','in','DESIGN',level=lv)
            for a,b in [(x-WIDTH/2-W,x-WIDTH/2),(x+WIDTH/2,x+WIDTH/2+W)]:
                p.block(a,b,LIP,YB,d.z[lv],d.ceiling[lv],'wall')
            p.finish()
    write(ROOT/'北侧辅助门槛.geojson',{'type':'FeatureCollection','features':spurs})
def entry(d,side):
    is_n=side=='N';q=read(ROOT/('contacts_R172.json' if is_n else 'contacts_R172_east.json'))
    ctr=0 if is_n else .10;w=q['stair_width_m']/2
    mouth=12.293 if is_n else 28.26;land=10.007 if is_n else 25.028
    end=Y if is_n else X;step=q['step_run_m'];num=q['risers']-1
    h=q['first_step_z_m'];rise=(F-h)/num
    def loc(t,v,z):return (v,t,z) if is_n else (t,v+.10,z)
    def place(k,a,b,r,z):
        p=d.piece(f'entry.{side}.{k}','stair','out','CAD SITE NORTH DESIGN',level='L1',walk='both')
        x0,y0,_=loc(a,-r,0);x1,y1,_=loc(b,r,0)
        foundation(p,d,x0,x1,y0,y1,lambda x,y:z-.061,'base')
        p.block(x0,x1,y0,y1,z-.061,z,'stone')
        p.finish(0 if k in ('step0','landing') else None)
    turn=[d.local(v)for v in [q['road'],*q['turns']]]
    posts=[[],[]]
    for j in range(num):
        t=mouth-step*j;z=h+rise*j
        place('step'+str(j),t-step,t,w,z);turn.append(loc(t-step*.48,0,z))
        for k,s in enumerate([-1,1]):posts[k].append(loc(t-step*.5,s*(w-.09),z))
    place('landing',end,land,4.525 if is_n else w,F)
    turn.extend([loc(land-.15,0,F),loc(end+.19,0,F),loc(end-.18,0,F),loc(end-.79,0,F)])
    if is_n:
        # The two brick screens are visible flanking the stair in the dated photograph.
        for s in (-1,1):
            p=d.piece('entry.brick.'+str(s),'parapet','out','NORTH DESIGN')
            for x in [s*2.439,s*4.321]:
                p.center(x,land-.21,F,.402,.422,.792,'fired')
                p.center(x,land-.21,F+.792,.446,.446,.069,'stone')
            for j in range(9):
                for u in seq(2.734,4.019,7):
                    if j not in (0,8) and (j+round(u*10))%3==0:continue
                    p.center(s*u,land-.21,F+j*.083,.179,.242,.085,'clay' if j%2 else 'fired')
            p.center(s*3.38,land-.21,F+.746,1.478,.288,.053,'stone')
            p.center(s*4.364,(Y+land-.401)/2,F,.241,land-.401-Y,.73,'clay')
            p.center(s*4.364,(Y+land-.401)/2,F+.73,.282,land-.401-Y,.044,'stone')
            p.finish()
        turn.append((0,0,F))
    else:
        for k,s in enumerate((-1,1)):
            p=d.piece('entry.east.rails.'+str(k),'railing','out','CAD DESIGN',level='L1')
            handrail(p,posts[k]+[loc(land-.135,s*(w-.09),F),loc(24.134,s*(w-.09),F),loc(X+.174,s*(w-.09),F)])
            p.finish()
        turn.append((0,.1,F))
    d.path('road.'+side,'L1',turn,.236)
    for k,pt in [('road',turn[0]),('step',turn[4]),('threshold',loc(end+.111,0,F))]:
        d.model['site_contacts'].append(dict(id=k+'.'+side,xyz=d.world(*pt)))
