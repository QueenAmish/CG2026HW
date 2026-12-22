"""Individual early casements with operable panels and segmental brick heads."""
from position import *
from cad import Kit,IN,OUT
from walls324 import SEL,outline
import math
def casement(name,wall,x,w,z,h,kind,thick):
    a=x-w*.5;b=x+w*.5
    k=Kit('frame.'+name,'window',refs=SEL,wall=wall)
    m=Kit('glass.'+name,'window',refs=SEL,wall=wall)
    # At the interior the eased edge returns 28 mm beyond the actual plaster.
    # The outside ears project past the opening without cutting into either jamb.
    k.side([(-thick-.028,z-.009),(-thick-.019,z),(-.071,z),(.113,z-.055),(.113,z-.135),
            (.087,z-.135),(.087,z-.116),(-thick-.021,z-.116),(-thick-.028,z-.107)],a,b,'sill')
    for l,r in [(a-.06,a),(b,b+.06)]:
        k.side([(.012,z-.055*.083/.184),(.113,z-.055),(.113,z-.135),(.087,z-.135),
                (.087,z-.116),(.012,z-.116)],l,r,'sill')
    for i in range(15):
        s=a-.07+(w+.14)*i/15+.0027;t=a-.07+(w+.14)*(i+1)/15-.0027
        f=lambda p:h+.075*(1-((p-x)/(.5*w+.07))**2)
        k.front([(s,h),(t,h),(t,f(t)+.139),(s,f(s)+.139)],.009,.040,'brick.dark'if i%2 else'brick.silk')
    for p in [a,b-.067]:k.box(p,p+.067,-.192,-.083,z,h,'oil')
    k.box(a+.067,b-.067,-.193,-.084,z,z+.061,'case')
    k.box(a+.067,b-.067,-.193,-.084,h-.067,h,'case')
    g=0 if kind in ('small','vent')else .313
    if g:
        k.box(a+.067,b-.067,-.191,-.089,h-.071-g,h-.009-g,'oil')
        for i in range(3):
            u=a+.067+(w-.134)*i/3;v=u+(w-.134)/3
            if i:k.box(u-.015,u+.015,-.156,-.105,h-.009-g,h-.067,'case')
            m.box(u+(.015 if i else 0),v-(.015 if i<2 else 0),-.136,-.128,h-.009-g,h-.067,'glass')
    top=h-.071-g if g else h-.067
    low=z+.061
    k.box(x-.028,x+.028,-.184,-.085,low,top,'case')
    # Each shutter has a return, hardware and stiles. The near original has dark narrow panes, with daylight in between.
    for j,(l,r)in enumerate([(a+.067,x-.028),(x+.028,b-.067)]):
        for u in [l,r-.025]:k.box(u,u+.025,-.163,-.069,low,top,'oil')
        k.box(l+.024,r-.024,-.152,-.069,low,low+.042,'case')
        k.box(l+.024,r-.024,-.152,-.069,top-.029,top,'case')
        bot=low+.042;high=top-.029
        n=4 if high-bot>1.12 else 3
        for col in range(2):
            p=l+.025 if col==0 else (l+r)*.5+.011
            q=(l+r)*.5-.011 if col==0 else r-.025
            if not col:k.box(q,q+.022,-.128,-.082,bot,high,'oil')
            for i in range(n):
                A=bot+i*(high-bot)/n;B=bot+(i+1)*(high-bot)/n
                if i:k.box(p,q,-.128,-.082,A-.012,A+.012,'oil')
                m.box(p,q,-.108,-.102,A+(.012 if i else 0),B-(.012 if i<n-1 else 0),'glass')
        u=r-.015 if j==0 else l+.015
        k.cub(u,-.168,bot+.33,.028,.068,.093,'brass')
        k.tube((u,-.20,bot+.33),(u,-.244,bot+.33),.009,'brass',9)
        if kind in ('wing','tall')and not name.startswith('rear'):
            hinge=a+.014 if j==0 else b-.014
            sign=-1 if j==0 else 1
            angle=math.radians(43 if name.startswith('west')else 24)
            length=min(w*.31,.36)
            def pt(u,v):return(hinge+sign*(u*math.cos(angle)-v*math.sin(angle)),.062+u*math.sin(angle)+v*math.cos(angle))
            def plank(u,t,v,y,Z,H):
                k.plan([pt(u,v),pt(t,v),pt(t,y),pt(u,y)],Z,H,'oil')
            for r0 in [0,length-.032]:plank(r0,r0+.032,-.021,.021,low,top)
            for level in (low,top-.052,low+(top-low)*.55):plank(.032,length-.032,-.022,.022,level,level+.05)
            for i in range(1,12):
                h0=low+(top-low)*i/12;plank(.032,length-.032,-.014,.014,h0,h0+.024)
            for h0 in [low+.09,top-.19]:
                k.tube((hinge,.061,h0),(hinge,.061,h0+.117),.015,'iron',8)
                k.box(hinge-.018,hinge+.018,-.083,.06,h0+.025,h0+.073,'iron')
    k.finish();m.finish()
def door(name,wall,x,w,z,hi,internal,room=None):
    a=x-w*.5;b=x+w*.5
    tag=IN if internal else OUT;t=.15 if internal else(.23 if name=='service'else TH)
    k=Kit('jamb.'+name,'door',group=tag,wall=wall,refs=SEL)
    leaf_h=min(2.214,hi-z-.079)
    for p in (a,b-.066):
        k.box(p,p+.066,-t-.018,.019,z,hi,'case')
        k.box(p-.019,p+.086,.019,.047,z,z+leaf_h+.049,'oil')
        k.box(p-.019,p+.086,-t-.046,-t-.018,z,z+leaf_h+.03,'oil')
    fanlight=hi-z-leaf_h>.154
    k.box(a+.066,b-.066,-t,.02,z+leaf_h,z+leaf_h+.071 if fanlight else hi,'case')
    k.box(a-.046,b+.046,.013,.072,z+leaf_h+.03,z+leaf_h+.079,'oil')
    if fanlight:
        k.box(a+.065,b-.065,-t,.016,hi-.047,hi,'case')
        for j in range(3):
            l=a+.066+(w-.132)*j/3;r=l+(w-.132)/3
            if j:k.box(l-.017,l+.017,-.109,-.051,z+leaf_h+.071,hi-.047,'oil')
            k.box(l+(.017 if j else 0),r-(.017 if j!=2 else 0),-.088,-.078,z+leaf_h+.071,hi-.047,'glass')
    k.finish(check=[5]if name in ('porch','service','kitchen')else[])
    pairs=w>1.20
    for side in [-1,1]if pairs else ([1] if name=='kitchen' else [-1]):
        k=Kit('leaf.'+name+'.%+d'%side,'door',group=tag,wall=wall,refs=SEL)
        u=x+side*(w*.5-.078)
        # Reception leaves swing toward the garden. The side link opens into the main hall.
        out=1 if name in ('porch','service')else-1
        pivot=.022 if out==1 else-t-.018
        v=pivot+out*(w-.149)*(.5 if pairs else 1.)
        l,r=sorted((v,pivot))
        for a0 in [l,r-.078]:k.box(u-.024,u+.024,a0,a0+.078,z+.021,z+leaf_h-.024,'case')
        for h,dh in [(.021,.155),(.902,.129),(leaf_h-.138,.114)]:k.box(u-.024,u+.024,l+.078,r-.078,z+h,z+h+dh,'case')
        k.box(u-.014,u+.014,l+.078,r-.078,z+.176,z+.902,'oak')
        if internal or name in ('kitchen','service'):
            k.box(u-.014,u+.014,l+.078,r-.078,z+1.031,z+leaf_h-.138,'oak')
            for d in [u-.017,u+.017]:k.cub(d,(l+r)*.5,z+1.552,.006,r-l-.246,.773,'case')
        else:
            for i in range(3):
                sub=(leaf_h-.138-1.031)/3
                bot=z+1.031+sub*i
                if i:k.box(u-.024,u+.024,l+.078,r-.078,bot-.014,bot+.014,'oil')
                k.box(u-.006,u+.006,l+.078,r-.078,bot+(.014 if i else 0),bot+sub-(.014 if i<2 else 0),'glass')
            k.box(u-.018,u+.018,(l+r)*.5-.014,(l+r)*.5+.014,z+1.031,z+leaf_h-.138,'oil')
        for h in [.196,1.056,1.96]:
            k.tube((u,pivot,z+h),(u,pivot,z+h+.095),.018,'iron',10)
        k.tube((u-.067,v-out*.075,z+.981),(u+.067,v-out*.075,z+.981),.016,'brass')
        for p in (-1.,1.):k.tube((u+.060*p,v-out*.075,z+.981),(u+.09*p,v-out*.075,z+.981),.029,'brass')
        k.finish()
def part(id,axis,at,a,b,z,h,pos=None,w=1.016):
    direction=(axis,at+.075)
    if pos is None:
        k=Kit('part.'+id,'wall',IN,refs=('DESIGN',),wall=direction)
        k.box(a,b,-.15,0.,z,z+h,'plaster');k.finish();return
    side=('E' if axis=='E' else'N')
    outline('part.'+id,direction,a,b,z,z+h,[(pos-w*.5,pos+w*.5,z,z+2.343)],.15,IN,('DESIGN',),True)
    door(id,direction,pos,w,z,z+2.343,True)
def rooms():
    for ix,z,height in [(1,0.,F2-.196),(2,F2,6.395-F2)]:
        t=str(ix)+'.'
        # Both entry leaves open into the side rooms, keeping the central axis free.
        part(t+'west','E',-1.8,V+TH,.35,z,height,-1.074)
        outline('part.'+t+'east',('W',1.725),V+TH,.35,z,z+height,[(-1.582,-.566,z,z+2.343)],.15,IN,('DESIGN',),True)
        door(t+'east',('W',1.725),-1.074,1.016,z,z+2.343,True)
        part(t+'west.back','N',.425,-X+TH,-1.725,z,height)
        part(t+'east.back','N',.425,1.725,X-TH,z,height)
        part(t+'rear.div','E',-1.832,1.935,Y-TH,z,height)
        part(t+'wash.div','E',.615,1.935,Y-TH,z,height)
        for name,a,b,x in [('rear',-7.055,-1.831,-3.171),('basin',-1.831,.69,-.588)]:
            outline('part.'+t+name,('S',1.785),a,b,z,z+height,[(x-.5,x+.5,z,z+2.343)],.15,IN,('DESIGN',),True)
            door(t+name,('S',1.785),x,1.,z,z+2.343,True)
    outline('part.kitchen.return',('N',1.995),WL+.245,WE-.222,UP,3.087,[(SERVICE-.494,SERVICE+.494,UP,UP+2.34)],.15,IN,('DESIGN',),True)
    door('washhouse',('N',1.995),SERVICE,.988,UP,UP+2.34,True)

