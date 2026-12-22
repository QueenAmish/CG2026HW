"""342 · former elementary dormitory 3 / publishing offices.
Blender -b -t 2 --factory-startup --disable-autoexec --python-exit-code 1 -P build_342.py
"""
import sys, math
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path[:0]=[str(ROOT),str(ROOT/'craft'),str(ROOT.parent/'east-red')]
from fabric import Site,seq
from joinery import (jamb_panel,wood_window,vent,fan_unit,door,partition,bond,
                     opening_intervals,rain_pipe,rotate_xy)
from roofcraft import cloud_ridge,tile_lane,edge_support
from steps import entrance,slab,half_turn
from math import pi

def outside(d):
    x,y,t=d.x,d.y,d.t;z1=d.z['L1'];z2=d.z['L2'];top=d.b['plate']
    sd=((0,-y),0);nd=((0,y),pi);wd=((-x,0),-pi/2);ed=((x,0),pi/2)
    gaps={k:[] for k in ['S','W','N','E']}
    south=d.b['facades']['south'];north=d.b['facades']['north']
    west=d.b['facades']['west'];east=d.b['facades']['east']
    for lv,z in [('L1',z1),('L2',z2)]:
        for i,xloc in enumerate(south):
            k='S.'+lv+'.'+str(i)
            if xloc==0 and lv=='L1':
                gaps['S'].append([-.96,.96,z,z+2.61])
                door(d,'S.entry',*sd,0,z,1.92,2.61,t,side=1,double=True,external=True,wood='dark')
                continue
            w=[1.242,.81,1.122,1.208,1.385,1.12,.924,1.176,1.154][i]
            h=1.71 if lv=='L1' else 1.63
            sill=z+(.846 if lv=='L1' else .869)
            gaps['S'].append([xloc-w/2,xloc+w/2,sill,sill+h])
            wood_window(d,k,*sd,xloc,sill,w,h,sashes=2 if w>.96 else 1,
                panes=(2 if w>.96 else 3,6 if i!=1 else 7),arch=lv=='L1' and i not in [2,6],
                opened=.82 if (lv,i) in [('L2',5),('L1',7)] else 0,
                source='PHOTO DESIGN' if i<2 else 'DESIGN',why='photo_estimated' if i<2 else 'inferred')
        # North office windows flank the two floor-to-landing stair lights.
        for i,u in enumerate(north):
            w=[1.17,1.07,1.024,.91,.714,.714,.929,1.15,1.07,1.08][i]
            if i in (4,5):
                lower=d.z['B1'] if lv=='L1' else z1
                sill=(z+lower)/2+.723;h=1.426
            else:sill=z+.947;h=1.538
            gaps['N'].append([-u-w/2,-u+w/2,sill,sill+h])
            wood_window(d,'N.'+lv+'.'+str(i),*nd,-u,sill,w,h,sashes=1 if w<.96 else 2,
                      panes=(2,5),opened=.655 if lv=='L2' and i==8 else 0,frame='wood')
        for i,u in enumerate(west):
            w=[1.047,1.062,.778,1.115,.845][i];sill=z+(.86 if i!=2 else 1.086)
            h=1.671 if i!=2 else 1.434
            gaps['W'].append([-u-w/2,-u+w/2,sill,sill+h])
            wood_window(d,'W.'+lv+'.'+str(i),*wd,-u,sill,w,h,sashes=2 if w>.91 else 1,
               panes=(1 if i==0 and lv=='L1' else 2,5),arch=i in (0,1,3) and lv=='L1',
               opened=1.38 if i==1 and lv=='L1' else (.88 if lv=='L2' and i==3 else 0),
               source='PHOTO DESIGN')
        for i,u in enumerate(east):
            w=[1.09,.798,.874,1.062][i];sill=z+.988
            gaps['E'].append([u-w/2,u+w/2,sill,sill+1.51])
            wood_window(d,'E.'+lv+'.'+str(i),*ed,u,sill,w,1.51,
                   sashes=2 if w>1 else 1,panes=(2,5),frame='wood')
    for key,frm,axes in [('S',sd,[-8.45,-6.34,-4.63,-2.56,2.48,4.52]),
                          ('W',wd,[-3.55,-2.16,0,1.75,3.55]),('N',nd,[-4.66,-2.6,2.56,4.55,6.45,8.4])]:
        for i,u in enumerate(axes):
            w=.844 if key!='W' else .754
            high=max(d.terrain(*rotate_xy(*frm,u+dx,-.103)) for dx in seq(-w/2,w/2,10))
            sill=max(18.685,high+.127);h=19.305-sill
            if h<.235:continue
            gaps[key].append([u-w/2,u+w/2,sill,sill+h])
            vent(d,key+'.B1.'+str(i),*frm,u,sill,w,h)
    for k,(pt,angle),a in [('S',sd,x),('W',wd,y),('N',nd,x),('E',ed,y)]:
        zbase=d.z['B1']-.271
        span=a if k in 'NS' else a-t
        p=d.piece('shell.'+k,'wall','out','BASE HIST PHOTO DESIGN',at=pt,ang=angle)
        jamb_panel(p,-span,span,0,t,zbase,top,gaps[k],'mortar')
        p.finish(0 if k=='S' else -2)
        # Interior lime return in the actual cut wall. This skin stops at every opening.
        q=d.piece('lime.'+k,'return','in','DESIGN',at=pt,ang=angle)
        jamb_panel(q,-span,span,t,t+.009,zbase+.024,top-.018,gaps[k],'wall');q.finish()
        q=d.piece('bond.'+k,'brick','out','PHOTO DESIGN',at=pt,ang=angle)
        bond(q,d,-a,a,18.132,26.258,gaps[k],.077,.246)
        q.finish()
        q=d.piece('foot.'+k,'plinth','out','PHOTO SITE DESIGN',at=pt,ang=angle)
        q.block(-a,a,-.022,0,zbase,18.132,'base')
        for xx,xx2 in opening_intervals(-a,a,gaps[k],19.47,19.735):
            q.block(xx,xx2,-.033,-.014,19.475,19.686,'clay')
            q.block(xx,xx2,-.058,-.014,19.67,19.714,'ashlar')
            q.block(xx,xx2,-.042,-.014,19.449,19.479,'fired')
            for i in range(round((xx2-xx)/.067)):
                pos=xx+.01+i*.067
                if pos+.056<xx2:q.block(pos,pos+.056,-.038,-.033,19.484,19.655,'soldier')
        for L,R,h,c,m in [(-a,a,26.09,.058,'fired'),(-a,a,26.148,.104,'clay')]:
            q.block(L,R,-.052,-.014,h,h+c,m)
        q.finish()
    # Separate masonry pilasters and continuous sill returns at photographed corners.
    for k,frm,axes in [('S',sd,[-9.83,-7.46,7.49,9.83]),('W',wd,[-4.79,4.79]),
                      ('N',nd,[-9.81,-5.52,5.54,9.81]),('E',ed,[-4.79,0,4.79])]:
        for i,u in enumerate(axes):
            p=d.piece(k+'.pier.'+str(i),'pier','out','PHOTO DESIGN',at=frm[0],ang=frm[1])
            p.block(u-.118,u+.118,-.047,-.014,19.714,26.08,'clay')
            for idx in range(81):
                zz=19.734+.077*idx
                p.block(u-.117,u+.117,-.053,-.047,zz,zz+.07,'clay' if idx%4 else 'fired')
            p.block(u-.157,u+.157,-.063,-.015,19.714,19.849,'fired')
            p.block(u-.157,u+.157,-.069,-.014,26.014,26.09,'soldier')
            p.finish()
    fan_unit(d,'S.condenser',*sd,-8.45,z2+.182,.81,'PHOTO DESIGN')
    fan_unit(d,'W.condenser',*wd,1.75,z2+.173,.78)
    fan_unit(d,'N.condenser',*nd,6.45,z2+.184,.816)
    for k,frm,u in [('S',sd,-7.58),('S',sd,7.37),('N',nd,-7.53),('N',nd,7.39)]:
        rain_pipe(d,k+'.rain.'+str(u),*frm,u,26.128,horizontal=.831,r=.042)
    # The door sits on a stone reveal independent of the floor finish.
    p=d.piece('S.saddle','threshold','out','SITE DESIGN',walk='both')
    p.block(-.96,.96,-y,-y+t,19.56,19.76,'stone')
    p.finish(6)

def pitched342(d):
    x,y=d.x,d.y;zt=d.b['plate'];r=d.b['ridge']
    e=x+.57;h=y+.831
    def slope(u):
        q=abs(u)/h;return 28.066-1.764*q-.185*q*(1-q)
    def lift(u):return .118*max(0,(abs(u)-x+.795)/1.365)**2
    # West and east are full gables. Fill the two ends against the segmented roof soffit.
    for key,a,b,angle,origin in [('W',-x,-x+d.t,-pi/2,(-x,0)),('E',x-d.t,x,pi/2,(x,0))]:
        p=d.piece(key+'.gable','wall','out','AIR PHOTO DESIGN')
        v=seq(-y,y,32)
        for l,m in zip(v,v[1:]):
            zL=slope(l)+lift(x)-.132;zM=slope(m)+lift(x)-.132
            if max(zL,zM)<=zt:continue
            p.extrude([(l,zt),(m,zt),(m,max(zM,zt+.001)),(l,max(zL,zt+.001))],a,b,'mortar','yz')
        p.finish()
        p=d.piece(key+'.gable.bond','brick','out','AIR DESIGN',at=origin,ang=angle)
        def extent(z):
            lo,hi=0,y
            for _ in range(15):
                q=(lo+hi)*.5
                if slope(q)+lift(x)-.147>z:lo=q
                else:hi=q
            return lo
        bond(p,d,lambda z:-extent(z),extent,26.258,27.929,[],.077,.246)
        p.finish()
    # Over both floors the timber plates are closed independently of the pitched roof.
    lid=d.piece('roof.ceiling','ceiling','out','DESIGN',walk='obstacle')
    lid.block(-x+d.t,x-d.t,-y+d.t,y-d.t,zt-.2,zt,'ceiling');lid.finish()
    xb=sorted([-e,-x,-x+.795,x-.795,x,e]+[-x-.25,x+.25])
    for sign,key in [(-1,'south'),(1,'north')]:
        roof=d.piece('roof.'+key,'roof','out','AIR PHOTO DESIGN')
        stops=seq(0,h,18)
        def hz(xx,yy):return slope(yy)+lift(xx)
        for a,b in zip(xb,xb[1:]):
            for j,(c,g) in enumerate(zip(stops,stops[1:])):
                l,m=sorted((sign*c,sign*g))
                roof.slab(a,b,l,m,lambda u,v:hz(u,v)-.148,hz,'slate')
                # Raised leading lip of each overlapping course.
                yl,ym=sorted((sign*(g-.021),sign*g))
                roof.slab(a,b,yl,ym,lambda u,v:hz(u,v)-.001,lambda u,v:hz(u,v)+.011,'tile')
        roof.finish(-1)
        for strip in range(6):
            p=d.piece('roof.'+key+'.tiles.'+str(strip+1),'roof_tile','out','AIR PHOTO DESIGN')
            for j,xx in enumerate(seq(-e+.074,e-.074,119)):
                if j//20!=strip:continue
                profile=[(xx,sign*yy,slope(yy)+lift(xx)-.004) for yy in stops]
                tile_lane(p,profile,(0,sign),'tile' if j%4 else 'slate',.054,'glaze')
            p.finish()
        p=d.piece('eave.'+key,'timber','out','PHOTO DESIGN')
        for xx in seq(-x-.445,x+.445,37):
            for dist0,dist1 in ((y-.016,y+.424),(y+.424,h-.07)):
                p.beam((xx,sign*dist0,slope(dist0)+lift(xx)-.193),
                       (xx,sign*dist1,slope(dist1)+lift(xx)-.193),.097,.113,'wood')
        for a,b in zip(xb,xb[1:]):
            p.beam((a,sign*(h-.086),slope(h)+lift(a)-.169),
                   (b,sign*(h-.086),slope(h)+lift(b)-.169),.088,.159,'dark')
            p.rod((a,sign*h,26.175+lift(a)),(b,sign*h,26.175+lift(b)),.061,'zinc',12)
        p.finish()
        edge_support(d,'eave.'+key+'.brackets',(0,sign*y),pi if sign>0 else 0,.762,
                  [-9.52,-7.29,-5.4,-3.55,-1.53,1.53,3.49,5.48,7.19,9.51],26.19,'PHOTO DESIGN')
    for k in (-1,1):
        p=d.piece('barge.'+str(k),'eave','out','DESIGN AIR')
        v=seq(-h,h,36)
        for a,b in zip(v,v[1:]):
            p.beam((k*(e-.018),a,slope(a)+lift(e)-.049),(k*(e-.018),b,slope(b)+lift(e)-.049),.097,.191,'wood')
            p.rod((k*e,a,slope(a)+lift(e)+.029),(k*e,b,slope(b)+lift(e)+.029),.062,'glaze',11)
        p.finish()
    cloud_ridge(d,'ridge.main',-e,e,r-.054,seq(-e,e,69),lift,.126,'ridge')

def circulation342(d):
    x,y,t=d.x,d.y,d.t;up=d.b['stair'];back=y-t;w=up['width']*.5
    slab(d,'B1',-x+.156,x-.156,-y+.156,y-.156)
    for lv in ['L1','L2']:
        slab(d,lv,-x+t,x-t,-back,back,(-w,w,up['ystart'],back))
    outside_route=entrance(d)
    down=half_turn(d,'B1','L1',0,up['width'],up['ystart'],up['ylanding'],back,10,'west')
    above=half_turn(d,'L1','L2',0,up['width'],up['ystart'],up['ylanding'],back,10,'west')
    z=d.z['L1'];entry=[*outside_route[-1:],(0,-.4,z),(0,0,z)]
    d.path('to_B1','B1',[*entry,(down[-1][0],0,z),*reversed(down),(down[0][0],0,d.z['B1'])])
    d.path('to_L2','L2',[*entry,(above[0][0],0,z),*above,(above[-1][0],0,d.z['L2'])])
    for k,z in d.z.items():
        for j,xx in enumerate((-w-.065,w+.065)):
            partition(d,'stair.'+str(j),k,(xx,.98),(xx,back))
        d.room(k,'gallery','横廊与折返梯','circulation',[-x+t,-.90,x-t,.85])
        p=d.piece(k+'.gallery.light','equipment','in','DESIGN',k+'.gallery',k)
        ceiling=(d.z['L1'] if k=='B1' else d.z['L2'] if k=='L1' else d.b['plate'])-.2
        for u in [-7.64,-3.84,0,3.84,7.64]:
            p.center(u,0,ceiling-.035,1.04,.193,.035,'zinc')
            p.center(u,0,ceiling-.057,1.002,.17,.022,'light')
        p.finish()

def build():
    d=Site(ROOT,{'tile':'938271','slate':'7e6a5e','ridge':'677163','clay':'b26e57','old':'995944'})
    outside(d);pitched342(d);circulation342(d)
    from rooms342 import program
    program(d)
    d.finish()
if __name__=='__main__':build()
