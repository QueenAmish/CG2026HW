"""The measured U return, two short end roofs, brick arch, basement and assembly of 338.
Blender 5.2, no user interface, two render threads. Measurements remain display values."""
from pathlib import Path
import sys,math
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'craft')]
from fabric import Site,read,seq,BASE
from math import pi
from courtyard338 import X,Y,Z,I,O,K,J,A,H,H0,court,steps
from gateway338 import portal
from joinery import jamb_panel,bond,wood_window,door,fan_unit,rain_pipe,opening_intervals,rotate_xy
from steps import half_turn
from roofs338 import roofs
from rooms338 import office
from tubework import sweep

T=.356;HIGH=28.132;LOW=27.186
def shell(d,key,fr,a,b,holes,top=HIGH,bt=H,ref='DESIGN',role='wall'):
    p=d.piece('body.'+key,role,'out',ref,at=fr[0],ang=fr[1])
    jamb_panel(p,a,b,0,T,bt,top,holes,'mortar');p.finish(0 if key in ('north','west','east.R','east.L','hall.court')else None)
    p=d.piece('inner.'+key,'return','in',ref,at=fr[0],ang=fr[1])
    jamb_panel(p,a,b,T,T+.008,bt,top,holes,'wall');p.finish()
    p=d.piece('face.'+key,'brick','out',ref,at=fr[0],ang=fr[1])
    bond(p,d,a,b,bt,top,holes,.0764,.236,.011)
    p.finish()
    p=d.piece('band.'+key,'plinth','out',ref,at=fr[0],ang=fr[1])
    for l,r in opening_intervals(a,b,holes,bt,bt+.117):
        p.block(l,r,-.025,-.01,bt,bt+.113,'fired')
    for l,r in opening_intervals(a,b,holes,top-.094,top):
        p.block(l,r,-.052,-.012,top-.094,top,'pale')
    if p.v:p.finish()

def window(d,k,fr,u,z,w=1.124,height=2.073,reference='DESIGN',open_angle=0,short=False):
    st='photo_estimated'if reference!='DESIGN' else 'inferred'
    wood_window(d,k,*fr,u,z,w,height,sashes=2 if w>=.941 else 1,
        panes=(2 if w>.94 else 3,3 if short else 5),opened=open_angle,source=reference,
        sill='fired',frame='blackwood',header=False,why=st)
    # Vertical brick headers, narrow masonry drip and broad dark rail beneath the high transom.
    p=d.piece(k+'.course','lintel','out',reference,at=fr[0],ang=fr[1],why=st)
    top=z+height
    grid=seq(u-w/2-.067,u+w/2+.067,max(9,round(w/.073)))
    for j,(a,b) in enumerate(zip(grid,grid[1:])):
        p.block(a+.003,b-.003,-.023,0,top,top+.141,'fired' if j%3 else 'old')
        p.block(a+.003,b-.003,-.039,-.006,z-.156,z-.061,'soldier'if j%4 else'clay')
    if not short and not open_angle:
        p.block(u-w/2+.046,u+w/2-.046,.053,.142,top-.478,top-.411,'blackwood')
    p.finish()
    return (u-w/2,u+w/2,z,top)

def pier(d,k,fr,u,width=.331):
    p=d.piece(k,'pier','out','PHOTO DETAIL DESIGN',at=fr[0],ang=fr[1])
    p.block(u-width/2,u+width/2,-.089,-.011,H,HIGH-.162,'mortar')
    for j,(a,b) in enumerate(zip(seq(H,HIGH-.161,43),seq(H,HIGH-.161,43)[1:])):
        p.block(u-width/2,u+width/2,-.096,-.089,a+.003,b-.003,'clay' if j%3 else 'fired')
    p.block(u-width*.562,u+width*.562,-.111,0,H,H+.111,'fired')
    p.block(u-width*.551,u+width*.551,-.111,0,HIGH-.164,HIGH-.067,'pale');p.finish()

def meeting_light(d,k,fr,u):
    """The rear faces of the paired windows are visible in SYSU 483651."""
    w=1.026;lo=H+.762;hi=H+2.83;trans=hi-.506
    l=u-w/2;r=u+w/2
    src='CONF HALL21 DESIGN'
    p=d.piece(k,'window','out',src,at=fr[0],ang=fr[1],why='photo_estimated')
    p.slab(l-.068,r+.068,-.078,T+.034,lo-.074,lambda x,y:lo+min(0,y*.112),'stone')
    for x in [l,r-.058]:
        p.block(x,x+.058,.117,.292,lo,hi,'blackwood')
    for h in [lo,trans,hi-.054]:p.block(l+.058,r-.058,.117,.292,h,h+.054,'blackwood')
    p.block(u-.025,u+.025,.141,.256,lo+.054,hi-.054,'blackwood')
    for x in seq(l+.081,r-.081,10)[1:-1]:
        if abs(x-u)>.036:p.rod((x,.229,trans+.054),(x,.229,hi-.054),.009,'iron',8)
    p.block(l+.058,r-.058,.179,.188,trans+.054,hi-.054,'glazing')
    p.block(l-.066,r+.066,T+.008,T+.037,hi-.028,hi+.038,'blackwood')
    for x in (l-.064,r):p.block(x,x+.064,T+.008,T+.036,lo,hi,'blackwood')
    for j,(a,b) in enumerate(zip(seq(l-.06,r+.06,15),seq(l-.06,r+.06,15)[1:])):
        p.block(a+.003,b-.003,-.023,0,hi,hi+.141,'fired' if j%3 else 'old')
        p.block(a+.003,b-.003,-.039,-.005,lo-.155,lo-.069,'soldier')
    p.finish()
    for j,(a,b) in enumerate([(l+.058,u-.025),(u+.025,r-.058)]):
        p=d.piece(k+'.s'+str(j+1),'casement','out',src,at=fr[0],ang=fr[1],why='photo_estimated')
        p.block(a,b,.172,.183,lo+.054,trans,'glazing')
        for x in (a,b-.037):p.block(x,x+.037,.142,.212,lo+.054,trans,'blackwood')
        for h in (lo+.054,lo+.788,trans-.038):p.block(a+.037,b-.037,.142,.212,h,h+.038,'blackwood')
        p.center((a+b)/2,.181,lo+.092,.018,.054,trans-lo-.122,'blackwood')
        p.center(b-.017 if j==0 else a+.017,.226,lo+.626,.016,.036,.118,'brass')
        p.finish()
    d.portals.append(dict(id=k,kind='window',center=d.world(*rotate_xy(*fr,u,T/2),(lo+hi)/2),
               axis_rad=fr[1],width=w,height=hi-lo,sill_z=lo,open_rad=0.))
    return l,r,lo,hi

def hardware(d):
    right=((X,0),pi/2);left=((-X,0),-pi/2);rear=((0,Y),pi)
    bow=((0,J),0)
    # The photographed entry faces the upper road. Both flared jambs look down it.
    xs=d.b['facades']['east']
    for key,a,b,panels in [('L',-K,A-1.823,xs[:2]),('R',A+1.823,Y,xs[-2:])]:
        gaps=[]
        for i,v in enumerate(panels):
            gaps.append(window(d,'east.'+key+str(i),right,v,H+.832,1.129,2.054,'DETAIL PHOTO DESIGN'))
        shell(d,'east.'+key,right,a,b,gaps,ref='PHOTO DETAIL DESIGN')
    for j,u in enumerate([A-2.039,A+2.039]):pier(d,'east.pier'+str(j),right,u,.368)
    portal(d)
    # The north and downhill west wall are inferred. Preserve a deeper west masonry surround.
    holes=[]
    for j,v in enumerate(d.b['facades']['west']):
        w=[1.136,1.132,1.407,.973,1.089][j]
        holes.append(window(d,'west.'+str(j),left,-v,H+(.723 if j==2 else .962),w,2.004,'DESIGN'))
    shell(d,'west',left,-Y,K,holes)
    gaps=[]
    for j,x in enumerate(d.b['facades']['north']):
        if abs(x)<6:
            gaps.append(meeting_light(d,'north.'+str(j),rear,-x))
        else:
            w={0:.922,1:.852,10:.924,11:1.006}[j]
            gaps.append(window(d,'north.'+str(j),rear,-x,H+1.011,w,1.782,'DESIGN'))
    shell(d,'north',rear,-X+T,X-T,gaps,ref='CONF DESIGN')
    # Five light axes on the north face of the courtyard, the jambs open toward opposite ends.
    openings=[]
    for i,x in enumerate([-5.385,5.385]):
        door(d,'court.door'+str(i),*bow,x,H,1.134,2.569,T,side=1,right_hinge=(i==1),external=True,wood='dark',
             glazed=False,header=False,source='COURT HALL22 DESIGN')
        openings.append([x-.567,x+.567,H,H+2.569])
    for j,x in enumerate([-2.984,0,2.984]):
        openings.append(window(d,'court.window'+str(j),bow,x,H+.833,1.027,1.946,'COURT DESIGN'))
    shell(d,'hall.court',bow,-I,I,openings,ref='COURT PHOTO DESIGN')
    for i,x in enumerate([-4.214,1.256,4.371]):
        p=d.piece('courtyard.light'+str(i),'lamp','out','COURT DESIGN',at=(x,J))
        p.center(0,-.055,H+2.026,.076,.091,.164,'bronze')
        p.rod((0,-.087,H+2.046),(0,-.185,H+2.094),.014,'iron')
        p.rod((0,-.185,H+2.053),(0,-.185,H+1.925),.047,'light',9,.036)
        p.rod((0,-.185,H+2.125),(0,-.185,H+2.041),.035,'bronze',9,.082)
        p.finish()
    # The inner side walls return past the two tall lights to a real east passage and a west doorway.
    for sign,k in [(-1,'west'),(1,'east')]:
        fr=((sign*I,0),-sign*pi/2)
        gaps=[]
        for j,y in enumerate([-3.332,-1.568]):
            gaps.append(window(d,k+'.court_glass'+str(j),fr,-sign*y,H+.887,1.012,1.883,'COURT DESIGN'))
        if sign==1:gaps.append([-1.521,.281,H,H+2.738])
        else:
            door(d,'west.court_door',*fr,.513,H,1.245,2.483,T,side=1,external=True,wood='dark',header=False)
            gaps.append([-.1095,1.1355,H,H+2.483])
        span=sorted([-sign*(-K+T),-sign*J])
        shell(d,'court.'+k,fr,*span,gaps,ref='COURT DESIGN')
        if sign<0:
            p=d.piece('sill.west_court','threshold','out','COURT DESIGN',walk='both')
            p.block(-I-T,-I,-.1095,1.1355,H-.152,H,'stone');p.finish()
        # One full gable, one window left exposed above the shoulder of each small end roof.
        frame=((0,-K),0);wx=7.583*sign
        opening=window(d,k+'.shoulder',frame,wx,H+.962,1.028,1.934,'COURT DESIGN')
        shell(d,k+'.gable',frame,*sorted([sign*I,sign*(X-T)]),[opening],ref='COURT DESIGN')
        # The low return includes an actual door from the court.
        low=((0,-Y),0)
        gap=window(d,k+'.low_window',low,sign*10.489,H+1.259,1.244,.923,'COURT DESIGN',short=True)
        shell(d,k+'.low_south',low,*sorted([sign*O,sign*X]),[gap],LOW,ref='COURT DESIGN')
        seat=((O*sign,0),-sign*pi/2)
        v=6.323*sign
        door(d,k+'.utility_door',*seat,v,H,1.002,2.301,T,side=1,external=True,wood='wood',glazed=False,header=False)
        shell(d,k+'.low_inside',seat,*sorted([sign*K,sign*(Y-T)]),
           [[v-.501,v+.501,H,H+2.301]],LOW,ref='COURT DESIGN')
        low_flank=right if sign==1 else left
        # Photo 058 shows the small horizontal light left of the rain pipe.
        side_open=[window(d,k+'.low_outer_window',low_flank,-6.195,H+1.233,1.071,.919,
                         'DETAIL PHOTO DESIGN',short=True)] if sign==1 else []
        shell(d,k+'.low_out',low_flank,*sorted([-sign*K,-sign*(Y-T)]),side_open,LOW,ref='DETAIL COURT DESIGN')
        # Gable and low wall occupy adjacent segments of the main footprint.
        p=d.piece(k+'.lower_bearing','wall','out','COURT DESIGN')
        p.block(*sorted([sign*O,sign*X]),-K,-K+.132,H-.133,H,'stone');p.finish()
    fan_unit(d,'court.condenser',(0,-K),0,7.574,H+.115,.811,'COURT DESIGN')
    p=d.piece('court.condenser.base','support','out','COURT DESIGN')
    p.block(7.197,7.926,-K-.376,-K-.079,Z,H+.072,'ashlar');p.finish()
    for k,fr,u,end in [('east',right,-4.977,1.092),('west',left,4.945,1.092),
                   ('rear1',rear,-6.677,.999),('rear2',rear,6.753,.999)]:
        rain_pipe(d,'pipe.'+k,*fr,u,28.066,end,.054)
    # The purple-blue downpipe is visible in the northwest inside corner, in 273 and PHOTO 4.
    p=d.piece('court.rain','downpipe','out','COURT PHOTO DESIGN',why='photo_estimated')
    x=-I+.112;y=J-.136
    sweep(p,'court.pipe',[(x+.145,y-.104,Z+.09),(x,y,Z+.202),(x,y,27.868),
          (x+.426,y-.38,28.169)],.055,'cobalt',bend=.112,n=20)
    for z in seq(Z+.471,27.833,5):
        p.rod((x,y,z),(x,y,z+.033),.061,'steel',12)
        p.block(x-.018,x+.018,y+.047,J,z,z+.033,'iron')
    p.finish()

def revetment(d):
    """Visible stepped plinth on the sloping sides. Base and all site contact faces stay fixed."""
    # Horizontal brick returns wrap the old stone foundation where the facade drops
    # below the entry level. Surveyed basement windows and the splayed entry stay open.
    panels=[
        ('north',((0,Y),pi),-X,I,20.031,H-.206),
        ('west',((-X,0),-pi/2),1.366,Y,19.105,H-.206),
        ('east0',((X,0),pi/2),-Y,A-2.019,23.328,H-.046),
        ('east1',((X,0),pi/2),A+2.019,Y,22.046,H-.046),
        ('southwest',((0,-Y),0),-X,-O,19.106,H-.049),
        ('southeast',((0,-Y),0),O,X,23.326,H-.049)]
    for key,fr,x0,x1,base,cap in panels:
        p=d.piece('revet.'+key,'cladding','out','SITE COURT DESIGN',at=fr[0],ang=fr[1])
        # Alternating headers and stretchers; the original ground window is only sampled
        # to stop invisible courses at depth on the uphill side.
        y=cap;row=0
        while y>base+.02:
            step=.078 if row<7 else .261
            tile=.229 if row<7 else .616
            u=x0-.5*tile*(row%2);bottom=max(y-step,base)
            while u<x1:
                l=max(u,x0)+.003;r=min(u+tile,x1)-.003
                if r>l+.011:
                    a=rotate_xy(*fr,(l+r)/2,-.012)
                    terrain=d.terrain(*a)
                    covered=key=='west' and r<=K and bottom>=H0-.17 and y<=H0+.986
                    if y>terrain-.24 and not covered:
                        m=('fired' if (int(u*10)+row)%4 else 'old') if row<7 else ('ashlar' if (int(u*10)+row)%5 else 'flint')
                        p.block(l,r,-.013 if row<7 else -.016,0,bottom+.003,y-.003,m)
                u+=tile
            y=bottom;row+=1
        if p.v:p.finish()
    # The gable ends and side reveals of the lower sheds are exposed above the soldier bands.
    from roofs338 import level,lowlevel
    for s in (-1,1):
        p=d.piece('gable.bond.'+str(s),'brick','out','COURT DESIGN',at=(0,-K))
        l,r=sorted([s*I,s*X])
        for row in range(29):
            z=HIGH+.0764*row;u=l-.118*(row%2)
            while u<r:
                a=max(l,u+.003);b=min(r,u+.233)
                top=min(level(a,-K),level(b,-K))-.146
                if b>a+.011 and top>z+.022:
                    p.block(a,b,-.012,0,z+.003,min(z+.073,top),'clay' if row%4 else 'fired')
                u+=.236
        p.finish()
        p=d.piece('shed.bond.'+str(s),'brick','out','DETAIL COURT DESIGN',
            at=(s*X,0),ang=s*pi/2)
        l,r=sorted([s*(-Y),s*(-K)])
        for row in range(11):
            z=LOW+.0764*row;u=l-.118*(row%2)
            while u<r:
                a=max(l,u+.003);b=min(r,u+.233)
                top=min(lowlevel(X,s*a),lowlevel(X,s*b))-.116
                if b>a+.011 and top>z+.022:
                    p.block(a,b,-.012,0,z+.003,min(z+.073,top),'clay' if row%4 else 'fired')
                u+=.236
        p.finish()
    # Clay returns close the exposed 356 mm wall ends at the two north corners.
    for s in (-1,1):
        p=d.piece('north.quoin.'+str(s),'brick','out','CONF SITE DESIGN',at=(0,Y),ang=pi)
        a,b=sorted((s*X,s*(X-T)))
        bond(p,d,a,b,H,HIGH,[],.0764,.236,.011)
        if s>0:bond(p,d,a,b,H0,H-.206,[],.0764,.236,.011)
        p.finish()

def platforms(d):
    # Support stone climbs continuously with the old field. Its hidden lower edge is below every original corner.
    p=d.piece('foot.special','plinth','out','SITE DESIGN')
    # The northwest corner stops at a separate structural plate, so no solid fills the basement.
    areas=[(-X,-I,-1.366,Y,19.151,H0-.20),(-X,-I,-K,-1.366,19.08,H-.164),
        (-X,-O,-Y,-K,19.095,H-.163),(-I,I,J,Y,20.017,H-.161),
        (I,X,-K,Y,22.01,H-.16),(O,X,-Y,-K,23.32,H-.16)]
    for x1,x2,y1,y2,lo,hi in areas:p.block(x1,x2,y1,y2,lo,hi,'base')
    p.finish()
    # Edge bands and exposed west basement. There is deliberately no invented second upper storey.
    p=d.piece('sole.B1','floor','out','ORAL DESIGN',level='B1',walk='both')
    p.block(-X,-I,-1.366,Y,H0-.20,H0-.032,'ashlar')
    p.block(-X,-I,-1.366,Y,H0-.032,H0,'floor');p.finish(6)
    lower=[]
    for j,v in enumerate([-.379,1.224,3.868,5.956]):
        h=H0+1.086
        lower.append(window(d,'basement.w'+str(j),((-X,0),-pi/2),-v,h,1.047,1.614,'ORAL DESIGN'))
    shell(d,'low.w',((-X,0),-pi/2),-Y,1.366,lower,H-.164,H0,'ORAL SITE DESIGN')
    low=[]
    for j,u in enumerate([7.659,9.751,11.128]):
        low.append(window(d,'basement.n'+str(j),((0,Y),pi),u,H0+1.317,.848,1.437,'ORAL DESIGN'))
    shell(d,'low.n',((0,Y),pi),I,X-T,low,H-.164,H0,'ORAL SITE DESIGN')
    shell(d,'low.e',((-I,0),pi/2),-1.366,Y-T,[],H-.164,H0,'ORAL SITE DESIGN')
    shell(d,'low.s',((0,-1.366),0),-X+T,-I-T,[],H-.164,H0,'ORAL SITE DESIGN')
    p=d.piece('sole.L1','floor','out','DESIGN',walk='both',level='L1')
    strips=[(-X,-I,-K,1.146),(-X,-11.744,1.146,Y),(-8.952,-I,1.146,Y),(-11.744,-8.952,7.07,Y),
      (-X,-O,-Y,-K),(-I,I,J,Y),(I,11.119,-K,Y),(11.119,X,-K,A-1.823),
      (11.119,X,A+1.823,Y),(O,X,-Y,-K)]
    for x0,x1,y0,y1 in strips:
        p.block(x0,x1,y0,y1,H-.164,H-.027,'ceiling')
        # The assembly room has its own tile-and-mortar finish and no coincident floor.
        xw,ys,xe,yn=d.b['meeting']['clear_box_xy']
        if x0>=xe or x1<=xw or y1<=ys or y0>=yn:
            p.block(x0,x1,y0,y1,H-.027,H,'floor')
            continue
        xs=sorted({x0,x1,max(x0,xw),min(x1,xe)})
        yy=sorted({y0,y1,max(y0,ys),min(y1,yn)})
        for u,v in zip(xs,xs[1:]):
            for l,r in zip(yy,yy[1:]):
                inside=xw<=(u+v)/2<=xe and ys<=(l+r)/2<=yn
                p.block(u,v,l,r,H-.027,H-.018 if inside else H,'floor')
    # A bearing course under the recess returns to the stone door saddle.
    for s in [-1,1]:
        p.extrude([(11.119,A+s*.913),(X,A+s*1.65),(X,A+s*1.823),(11.119,A+s*1.823)],H-.162,H,'fired')
    p.finish(-1)
    # Stone and brick courses below the west wall.
    for key,pt,ang,l,r in [('west',(-X,0),-pi/2,-Y,K),('north',(0,Y),pi,-X,X)]:
        p=d.piece('base.'+key,'plinth','out','SITE DESIGN',at=pt,ang=ang)
        p.block(l,r,-.065,-.002,H-.206,H,'ashlar')
        if key=='west':
            for j,(a,b)in enumerate(zip(seq(H0,H0+.974,5),seq(H0,H0+.974,5)[1:])):
                for q in seq(l+.446,r-.438,13):
                    p.block(q-.408,q+.408,-.037,0,a+.004,b-.004,'flint'if j%2 else 'ashlar')
            p.block(l,r,-.072,0,H0-.167,H0+.016,'stone')
        p.finish()
    # The published high west corner serves B1. Both landing openings terminate on supported slabs.
    way=half_turn(d,'B1','L1',-10.348,2.792,1.146,5.032,7.07,12,'east')
    low,hi=way[0][0],way[-1][0]
    d.path('court_to_basement','B1',[(-5.385,J+.555,H),(-5.385,.89,Z),(-5.754,.513,Z),
            (-6.188,.513,Z),(-6.581,.513,H),(-7.564,.513,H),(hi,.513,H),*reversed(way),(low,.428,H0),(-7.727,.428,H0)])
    steps(d);court(d)
    for k,pt in [('east_foot',(X+.176,2.693)),('north_west',(-X-.197,Y-.726))]:
        # Keep the separate exterior-only samples away from the upper approach and its side return.
        if k!='east_foot':d.model['site_contacts'].append(dict(id=k,xyz=d.world(*pt,d.terrain(*pt))))

def build():
    BASE.update({'pale':(.83,'dfd7c1',.79,0),'cobalt':(.55,'174481',.32,.06),'ink':(.376,'252831',.61,.05),
       'red':(.503,'813523',.65,0),'cream':(.818,'ebe5d6',.64,0),'bronze':(.491,'594535',.54,.62),
       'gold':(.645,'bf9f5e',.44,.53),'paver':(.676,'a69081',.82,0),'blackwood':(.386,'221f21',.54,0)})
    d=Site(ROOT,{'tile':'21437a','slate':'253b67','glaze':'133b82','ridge':'113a78','clay':'aa6149',
       'ochre':'b5664e','fired':'95543f','old':'874633','soldier':'904731','mortar':'876a57',
       'stone':'b9ab98','ashlar':'afa496','base':'847769','floor':'a38d77'})
    hardware(d);platforms(d);roofs(d);office(d);revetment(d)
    d.finish()
if __name__=='__main__':build()
