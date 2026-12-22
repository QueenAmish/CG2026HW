"""North rebate, west two-storey range, taller east core and two individual ground additions."""
from position import *
import cad,math,random
from cad import Kit,OUT,IN,labels
SURV=('JUN','NOV','DESIGN')
FRONT=('NORTH10','NOV','DESIGN')
BASE=('R171','NOV','DESIGN')
def floor():
    k=Kit('fabric.perimeter','site',walk='both',refs=BASE)
    k.plan(MAIN,-.752,-.145,'basalt')
    k.finish(check=[0,2,5,8])
    k=Kit('bearing.edge','site',walk='both',refs=BASE)
    for path in cad.ground['rim']:
        for p,q in zip(path,path[1:]):
            x,y,z,X,Y,Z=p
            u,v,w,U,V,W=q
            ring=[(x,y,z+.015),(X,Y,Z+.015),(U,V,W+.015),(u,v,w+.015)]
            k.prism(ring,(0.,0.,-.082),'stone')
    k.finish()
    base=Kit('L1.finish','floor',walk='both',refs=BASE)
    base.plan(MAIN,-.145,-.028,'stone')
    base.plan(MAIN,-.028,0.,'terra')
    base.finish(check=[10,17])
    for level,z in [('L2',L2),('L3',L3)]:
        f=Kit(level+'.finish','floor',walk='both',refs=SURV)
        a=.0 if level=='L2'else 18.85
        # Through opening from .30 to 4.90 before any stair is inserted.
        f.box(a,27.02,0,6.7,z-.19,z,'terra')
        if level=='L2':f.box(7.52,18.85,6.7,8.25,z-.19,z,'terra')
        f.box(27.02,30.75,4.90,6.70,z-.19,z,'terra')
        f.box(27.02,30.75,0.,.305,z-.19,z,'terra')
        f.box(30.448,30.75,.305,4.9,z-.19,z,'terra')
        f.finish(check=[4,6])
    for n,z,rect in [('west',6.94,(0,18.85,0,6.7)),('portal',6.94,(7.52,18.85,6.7,8.25)),
           ('east',9.89,(18.85,30.75,0,6.7)),('hall',3.62,(18.85,30.75,6.7,13.70)),('service',3.62,(18.85,30.75,-3.18,0))]:
        k=Kit('lid.'+n,'ceiling',refs=SURV)
        k.box(*rect,z-.19,z,'plaster')
        k.finish()
    for level,z,spans in [('L1',0.,[(0.,18.85,0.,6.70),(7.52,18.85,6.7,8.25),(18.85,30.75,-3.18,13.7)]),('L2',L2,[(0.,26.92,0.,6.7),(7.52,18.85,6.7,8.25)]),('L3',L3,[(18.85,26.9,.0,6.7)])]:
        k=Kit(level+'.grid','finish',IN,refs=('DESIGN',))
        for a,b,u,v in spans:
            n=round((b-a)/.925)
            for i in range(1,n):
                t=a+i*(b-a)/n;k.box(t-.0016,t+.0016,u+.033,v-.033,z,z+.0007,'stone')
            n=round((v-u)/.925)
            for i in range(1,n):
                t=u+i*(v-u)/n;k.box(a+.035,b-.035,t-.0016,t+.0016,z,z+.0007,'stone')
        k.finish()
def porch():
    # The flight is set on surveyed public ground, with an opening on the same alignment as the CAD north step.
    for name,y0,y1,z in [('entry.platform',8.25,10.23,0.),('entry.riser.2',10.23,10.59,-.151),('entry.riser.1',10.59,10.95,-.302)]:
        h=Kit(name,'stair',walk='both',refs=BASE)
        h.box(7.68,18.65,y0,y1,-.463,z-.041,'stone')
        h.box(7.68,18.65,y0,y1,z-.041,z,'step')
        h.box(7.68,18.65,y1,y1+.012,z-.035,z-.002,'sill')
        for off in [.068,.091,.114]:h.box(7.734,18.59,y1-off-.004,y1-off+.004,z,z+.0014,'basalt')
        for i in range(1,11):
            x=7.68+(18.65-7.68)*i/11
            h.box(x-.002,x+.002,y0,y1,z,z+.0008,'basalt')
        h.finish(check=[12,13])
    h=Kit('entry.endposts','plinth',refs=FRONT)
    for a in (7.68,18.44):
        h.box(a,a+.21,8.25,10.23,0,.115,'stone')
        h.box(a-.01,a+.22,8.25,10.245,.115,.148,'sill')
        for x in [a+.008,a+.203]:
            for j in range(3):h.cub(x,10.0,.036*j+.026,.016,.34,.024,'basalt')
    h.finish()
    b=Kit('bed.NW','site',refs=FRONT,walk='both')
    for x0,x1,u,v in [(5.21,5.33,6.70,8.84),(7.40,7.52,6.70,8.84),(5.33,7.4,8.72,8.84),(5.33,7.4,6.70,6.82)]:
        b.box(x0,x1,u,v,-.473,-.13,'stone')
        n=round(max(x1-x0,v-u)/.089)
        for i in range(n):
            if x1-x0>v-u:
                a=x0+i*(x1-x0)/n;b.box(a+.002,a+(x1-x0)/n-.002,u-.003,v+.003,-.30,-.089,'trim')
            else:
                a=u+i*(v-u)/n;b.box(x0-.003,x1+.003,a+.002,a+(v-u)/n-.002,-.30,-.089,'trim')
    b.box(5.33,7.40,6.82,8.72,-.455,-.17,'roof.bed')
    b.finish()
def remain(a,b,gaps):
    prev=a
    for x,u in sorted(gaps):
        if u<=prev or x>=b:continue
        if x>prev+.002:yield prev,min(x,b)
        prev=max(prev,u)
    if prev<b-.002:yield prev,b
def pierced(k,a,b,z,h,holes,t,outer,inner):
    col=sorted(set([a,b]+[s for hole in holes for s in hole[:2]]))
    row=sorted(set([z,h]+[s for hole in holes for s in hole[2:4]]))
    assert col[0]>=a-.0001 and col[-1]<=b+.0001 and row[0]>=z-.0001 and row[-1]<=h+.0001,(k.name,col,row,z,h)
    solid=set()
    for i,(l,r)in enumerate(zip(col,col[1:])):
        for j,(c,d)in enumerate(zip(row,row[1:])):
            if not any(q[0]<(l+r)/2<q[1]and q[2]<(c+d)/2<q[3]for q in holes):solid.add((i,j))
    ids={}
    def vrt(i,j,s):
        if (i,j,s)not in ids:ids[i,j,s]=k.vert([(col[i],s,row[j])])
        return ids[i,j,s]
    for i,j in sorted(solid):
        p,q=[[vrt(i,j,s),vrt(i,j+1,s),vrt(i+1,j+1,s),vrt(i+1,j,s)]for s in (0.,-t)]
        k.face(tuple(p),outer);k.face(tuple(q[::-1]),inner)
        for n,(u,v)in enumerate([(-1,0),(0,1),(1,0),(0,-1)]):
            if (i+u,j+v)in solid:continue
            m=(n+1)%4
            k.face((p[m],p[n],q[n],q[m]),outer)
def masonry(name,wall,a,b,z,h,holes,light):
    g=Kit('bond.'+name,'masonry',wall=wall,refs=FRONT)
    rng=random.Random(1948+sum(ord(i)*(1+idx)for idx,i in enumerate(name)))
    pitch=.249 if not light else .251
    height=.078 if not light else .063
    lo=z+.18 if z==0. else z+.016
    n=round((h-lo)/height)
    for j in range(n):
        base=lo+j*(h-lo)/n;c=base+.004;d=base+(h-lo)/n-.003
        gaps=[(l-.006,r+.006)for l,r,v,w in holes if c<w+.012 and d>v-.012]
        for l,r in remain(a,b,gaps):
            start=a-pitch*(.50*(j%2)if not light else .0)
            i=math.floor((l-start)/pitch)
            while start+i*pitch<r-.0001:
                u=max(start+i*pitch,l)+.003;v=min(start+(i+1)*pitch,r)-.003;i+=1
                if v-u<.015:continue
                co='ochre' if light else 'stone.brick.'+str(rng.choice([0,1,1,1,2,2,2,3,4]))
                g.box(u,v,0.,rng.uniform(.0091,.0124),c,d,co)
    g.finish()
def exterior_wall(name,side,d,a,b,z,h,centres,door=None,light=False):
    wall=(side,d)
    holes=[]
    for item in centres:
        x,width,bot,top=item
        holes.append((x-width*.5,x+width*.5,z+bot,z+top))
    if door:
        u,w=door
        holes.append((u-w*.5,u+w*.5,z,z+3.025))
    m=Kit('body.'+name,'wall',wall=wall,refs=FRONT if name.startswith(('rebate','north','west'))else SURV)
    pierced(m,a,b,z,h,holes,.30,'clay.mortar','plaster')
    m.finish(check=[0,-1])
    a,b={
        'west.end.1':(0.,6.70),'west.end.2':(0.,6.70),'rebate.1':(6.70,8.25),'rebate.2':(6.70,8.25),
        'return.2':(6.70,8.25),'hall.return':(8.25,13.70),'storage.return':(-3.18,0.),
        'east.1':(-3.18,13.70),'east.2':(0.,6.70),'east.high.E':(0.,6.70),'step.gable':(0.,6.70)
    }.get(name,(a,b))
    # Tile every exposed return at the jamb, including the depth of the adjacent wall. No projecting ceiling band crosses the letters.
    if side in 'WE':a-=.011;b+=.011
    masonry(name,wall,a,b,z,h,holes,light)
    # The long belt at the base continues around the photographed corner. It stops at the door.
    k=Kit('base.'+name,'trim',wall=wall,refs=FRONT)
    if z==0.:
        for l,r in remain(a,b,[p[:2]for p in holes if p[2]<.1]):
            k.box(l,r,0,.013,-.39,.002,'range')
            for j in range(5):
                e=-.387+j*.076;k.box(l,r,.013,.021,e,e+.07,'stone.brick.3')
            # The continuous stone return is modelled in belt(), including both convex and re-entrant corners.
    else:
        k.box(a,b,0.,.005,z-.19,z+.016,'clay.mortar')
        count=max(1,round((b-a)/.249))
        for j in range(3):
            for i in range(count):
                u=a+i*(b-a)/count
                k.box(u+.003,u+(b-a)/count-.003,.005,.011,z-.188+.068*j,z-.126+.068*j,'ochre'if light else 'stone.brick.'+str((i+j)%3))
    if name.startswith('rebate.')or abs(h-3.43)<.001:
        k.box(a,b,.009,.013,h-.011,h,'ochre' if light else 'stone.brick.2')
    else:k.box(a,b,.009,.038,h-.053,h,'trim'if light else 'stone.brick.0')
    k.finish()
    from fenestration import window
    for j,pos in enumerate(holes[:len(centres)],1):window(name+'.%02d'%j,wall,pos,name in ('north.west.1','west.end.1') or name.startswith('south.west.1'),light)
def belt():
    k=Kit('base.perimeter.returns','trim',refs=FRONT)
    normals=[]
    for a,b in zip(MAIN,MAIN[1:]+MAIN[:1]):
        length=math.dist(a,b);normals.append(((b[1]-a[1])/length,(a[0]-b[0])/length))
    def ring(pt,n):
        return [(pt[0]+d*n[0],pt[1]+d*n[1],z)for d,z in [(0,0),(.089,.0),(.117,.041),(.117,.142),(.075,.178),(0,.178)]]
    corners=[ring(pt,(normals[i-1][0]+normals[i][0],normals[i-1][1]+normals[i][1]))for i,pt in enumerate(MAIN)]
    for i,left in enumerate(corners):
        right=corners[(i+1)%len(corners)]
        if i==6:
            k.sweep([left,ring((14.35,8.25),(0.,1.))],'sill')
            k.sweep([ring((11.89,8.25),(0.,1.)),right],'sill')
        else:k.sweep([left,right],'sill')
    k.finish()
def shell():
    floor();porch();belt()
    for level,z,hi in [(1,0.,3.43),(2,L2,6.75)]:
        tag='.'+str(level)
        def pane(x,w=1.65):return(x,w,.88 if level==1 else .81,2.909 if level==1 else 2.796)
        exterior_wall('north.west'+tag,'N',6.70,0.,7.82,z,hi,[pane(1.92,1.682),pane(5.624,1.681)])
        exterior_wall('west.end'+tag,'W',0.,.30,6.40,z,hi,[pane(1.835,1.55),pane(4.897,1.558)])
        exterior_wall('rebate'+tag,'W',7.52,6.70,7.95,z,hi,[],light=True)
        bays=[pane(9.34,1.755),pane(16.911,1.745)]
        if level==2:bays.insert(1,pane(13.12,2.346))
        exterior_wall('north.counter'+tag,'N',8.25,7.52,19.15 if level==1 else 18.85,z,hi,bays,(PORTAL,2.46)if level==1 else None,True)
        westwindows=[pane(u,w)for u,w in [(1.93,1.56),(5.61,1.56),(10.18,2.16),(15.94,2.13)]]
        if level==1:exterior_wall('south.west.1','S',0,0,19.15,z,hi,westwindows)
        else:
            exterior_wall('south.west.2','S',0,0,30.75,z,hi,westwindows+[pane(20.80,1.76),pane(24.69,1.77),(28.57,1.748,2.14,2.836)])
            exterior_wall('return.2','E',18.85,6.70,7.95,z,hi,[],light=True)
            exterior_wall('north.east.2','N',6.7,18.55,30.75,z,hi,[(u,1.665,1.08,2.73)for u in (20.84,24.76,28.66)])
            exterior_wall('east.2','E',30.75,.30,6.40,z,hi,[(2.47,1.66,1.22,2.81),(5.419,1.09,1.03,2.71)])
    exterior_wall('north.hall','N',13.70,18.85,30.75,0,3.43,[(u,1.66,.972,2.77)for u in (20.57,23.39,26.21,29.03)])
    exterior_wall('hall.return','W',18.85,8.25,13.40,0,3.43,[(10.88,1.76,1.29,2.67)])
    exterior_wall('east.1','E',30.75,-2.88,13.4,0,3.43,[(-1.51,1.38,2.375,2.961),(2.22,1.38,1.24,2.764),(5.38,1.26,1.021,2.77),(7.478,.790,1.74,2.80),(12.783,.790,1.74,2.80)])
    exterior_wall('south.records','S',-3.18,18.85,30.75,0,3.43,[(20.48,1.37,1.34,2.77),(23.74,1.39,1.34,2.77),(26.73,1.31,2.29,2.976),(29.10,1.31,2.29,2.976)])
    exterior_wall('storage.return','W',18.85,-2.88,0,0,3.43,[(-1.51,1.16,1.34,2.67)])
    for side,y in [('N',6.7),('S',0)]:
        exterior_wall('east.high.'+side,side,y,18.85,30.75,L3,9.7,[(u,1.42,.90,2.36)for u in (20.89,24.78,28.62)])
    exterior_wall('east.high.E','E',30.75,.30,6.40,L3,9.70,[(2.44,1.45,1.16,2.34),(5.42,1.10,.90,2.29)])
    exterior_wall('step.gable','W',18.85,.30,6.40,L3,9.70,[])

