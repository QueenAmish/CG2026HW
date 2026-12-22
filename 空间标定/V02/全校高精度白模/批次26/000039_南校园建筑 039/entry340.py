"""Both exterior steps, granite borders, planted retaining beds and balcony ironwork for 340."""
import math
from math import cos,sin,pi
from fabric import seq
from steps import foundation,handrail

def approach(d,record,key,n,bottom,axis,w,run,z0,grade,base_end,landing):
    z=d.z['L1']
    pts=[d.local(record['road'])]
    for knot in [*record['turns'],[axis,0,0]]:
        v=d.local(knot) if knot!=[axis,0,0] else [axis,bottom-.099,0]
        a,b=pts[-1][:2];c,e=v[:2]
        m=max(1,math.ceil(math.hypot(c-a,e-b)/.241))
        for j in range(1,m+1):
            x=a+(c-a)*j/m;y=b+(e-b)*j/m
            pts.append((x,y,d.terrain(x,y)))
    posts=[]
    for j in range(n-1):
        front=bottom+j*run;back=front+run
        xa=axis-w*.5;xb=axis+w*.5
        q=z0+(z-z0)*j/(n-1);fall=grade*max(0,1-j/max(n-2,1))
        def top(x,y):return q+(x-axis)*fall
        def sub(x,y):return top(x,y)-.053
        p=d.piece(key+'.step.'+str(j+1),'stair','out','PHOTO SITE DESIGN',level='L1',walk='both')
        foundation(p,d,xa,xb,front,back,sub,'ashlar')
        p.slab(xa,xb,front,back,sub,top,'stone')
        p.slab(xa+.003,xb-.003,front-.018,front,lambda x,y:top(x,y)-.029,lambda x,y:top(x,y)-.002,'stone')
        for dy in (.028,.049):
            p.slab(xa+.032,xb-.032,front+dy,front+dy+.008,top,lambda x,y:top(x,y)+.0016,'flint')
        p.finish(0 if j==0 else None)
        pts.append((axis,front+run*.497,q))
        posts.append([xa+.071,front+run*.48,top(xa+.071,front)])
    x1,x2=landing
    p=d.piece(key+'.landing','stair','out','PHOTO SITE DESIGN',level='L1',walk='both')
    foundation(p,d,x1,x2,back,base_end,lambda x,y:z-.094,'ashlar')
    p.block(x1,x2,back,base_end,z-.094,z,'stone')
    p.block(x1+.002,x2-.002,back-.019,back,z-.057,z-.003,'stone')
    p.finish(4)
    pts.append((axis,back+.116,z));return pts,posts

def rail_orbs(p,points):
    handrail(p,points,kind='rust')
    for x,y,z in [points[0],points[-1]]:
        for i,(r0,r1) in enumerate(zip([.027,.042,.05,.047,.035],[.042,.05,.047,.035,.005])):
            p.rod((x,y,z+.933+.016*i),(x,y,z+.949+.016*i),r0,'brass',12,r1)

def entrances(d):
    records=d.site_record
    stair,_=approach(d,records,'lecture',4,-5.103,3.559,1.97,.344,19.444,.018,-3.71,(2.488,4.63))
    west,posts=approach(d,records['west_entry'],'west',7,-.428,-9.102,1.308,.306,19.055,.096,3.144,(-9.756,-8.41))
    z=d.z['L1']
    # A full-depth stone seat returns the west stairs to the plinth.
    p=d.piece('west.side_return','plinth','out','PHOTO DESIGN')
    for i in range(6):
        top=19.055+i*(z-19.055)/6+.096*(1-i/5)*.654
        p.block(-8.448,-8.41,-.428+i*.306,-.122+i*.306,18.704,top-.016,'ashlar')
    p.finish()
    posts.extend([[-9.685,1.493,z],[-9.685,2.302,z],[-9.685,3.076,z],[-8.498,3.076,z]])
    rail_orbs_p=d.piece('west.flank','railing','out','PHOTO DESIGN')
    rail_orbs(rail_orbs_p,posts);rail_orbs_p.finish()
    p=d.piece('porch.rails','railing','out','PHOTO DESIGN')
    for x1,x2 in [(-.643,.653),(1.183,2.519),(4.597,5.939),(6.46,7.927)]:
        rail_orbs(p,[(u,-3.578,z) for u in [x1,x2]])
    p.finish()
    p=d.piece('sill.side','threshold','out','PHOTO DESIGN',walk='both')
    p.block(-8.41,-8.066,1.624,2.942,z-.2,z,'stone');p.finish()
    p=d.piece('sill.hall','threshold','out','PHOTO DESIGN',walk='both')
    p.block(2.822,4.296,-1.872,-1.528,z-.2,z,'stone');p.finish(4)
    # The recessed porch is real, with an independent bearing surface between slab and outside stairs.
    p=d.piece('porch.floor','floor','out','PHOTO CAD DESIGN',level='L1',walk='both')
    p.block(-1.119,8.41,-3.71,-1.872,z-.2,z-.034,'ashlar')
    panels=seq(-1.119,8.41,13)
    for a,b in zip(panels,panels[1:]):p.block(a+.001,b-.001,-3.71,-1.872,z-.034,z,'stone')
    p.finish()
    # The west door is a separate, active point of entry rather than a painted side grille.
    west.extend([(-9.102,2.283,z),(-8.496,2.283,z),(-7.532,2.283,z),(-6.456,2.283,z)])
    stair.extend([(3.559,-3.78,z),(3.559,-3.371,z),(3.559,-2.186,z),(3.559,-1.81,z),
              (3.559,-1.239,z),(3.559,.685,z)])
    d.path('west_to_stair','L1',west)
    d.path('approach_south','L1',stair)
    for k,p in [('lecture.threshold',stair[-3]),('lecture.top',stair[-6]),('west.road',west[0]),('west.foot',west[-11]),
                ('west.landing',west[-4]),('west.door',(-8.301,2.283,z))]:
        d.model['site_contacts'].append(dict(id=k,xyz=d.world(*p)))
    return stair,west

def leaf(p,x,y,z,height,w,az,spread,phase,tag):
    """Tapered, cupped, twisted blade with a narrow margin and raised vein."""
    verts=[];faces=[]
    for i in range(9):
        t=i/8
        span=w*(.387+.715*sin(pi*t*.863))*(1-t**5.421)
        span=max(.0015,span)
        a=az+.37*sin(phase+t*2.83)
        s=spread*(t**1.52);u=x+s*cos(az);v=y+s*sin(az)
        tip=z+height*t-.035*t**7
        for j,k in enumerate([-1,-.82,0,.82,1]):
            bend=(1-abs(k))*.189*span*.5
            verts.append((u+cos(a)*bend-sin(a)*span*k*.5,v+sin(a)*bend+cos(a)*span*k*.5,tip-.008*abs(k)))
        if i:
            q=(i-1)*5
            for j in range(4):
                face=[q+j,q+j+1,q+j+6,q+j+5]
                mat='margin' if j in (0,3) else ('leaf3' if (i+int(phase))%4==0 else tag)
                faces.append((face,mat))
    for f,m in faces:
        p.mesh([verts[k] for k in f],[(0,1,2,3)],m,True)

def plants(d):
    # Site 1/2 show a low continuous hedge to the west and the distinctly upright leaves at the door.
    for k,(a,b) in enumerate([(-8.161,2.49),(4.633,8.266)]):
        y0,y1=-4.441,-3.776
        zstack=19.39 if not k else 19.626
        p=d.piece('bed.'+str(k),'planter','out','PHOTO SITE DESIGN')
        def rim(x,y):return max(zstack,d.terrain(x,y)+.274)
        # Copy the exact grade for the bounding masonry. The top is set in low ashlar courses.
        stops=seq(a,b,17 if k==0 else 6)
        for j,(l,r) in enumerate(zip(stops,stops[1:])):
            z=19.417 if l<-.66 else (19.484 if l<3 else 19.629)
            foundation(p,d,l,r,y0,y1,lambda x,y:z-.083,'base')
            p.block(l,r,y0,y0+.096,z-.083,z,'ashlar')
            p.block(l,r,y1-.095,y1,z-.083,z,'ashlar')
            p.block(l+.003,r-.003,y0-.01,y0+.109,z,z+.035,'stone')
            p.block(l+.003,r-.003,y1-.11,y1+.005,z,z+.035,'stone')
            if j==0:p.block(l,l+.104,y0+.096,y1-.095,z-.083,z+.035,'stone')
            if j==len(stops)-2:p.block(r-.104,r,y0+.096,y1-.095,z-.083,z+.035,'stone')
            p.block(l+(.104 if not j else 0),r-(.104 if j==len(stops)-2 else 0),
                    y0+.096,y1-.095,z-.083,z-.03,'humus')
        p.finish()
        p=d.piece('planting.'+str(k),'plant','out','PHOTO DESIGN')
        n=round((b-a)/.359)
        for i in range(n):
            x0=a+.212+(b-a-.424)*i/(n-1)
            y=-4.107+d.rng.uniform(-.081,.081)
            j=min(len(stops)-2,max(0,int((x0-a)/(b-a)*(len(stops)-1))))
            l=stops[j];z=(19.417 if l<-.66 else (19.484 if l<3 else 19.629))-.03
            if x0<-.45:
                # Low twigged hedge leaves the photographed grey coping exposed.
                for b0 in range(5):
                    e=x0+d.rng.uniform(-.143,.143);f=y+d.rng.uniform(-.134,.134)
                    g=z+d.rng.uniform(.157,.34)
                    p.rod((x0,y,z-.008),(e,f,g-.096),.009,'bark',6,.006)
                    p.rod((e,f,g-.102),(e,f,g),.0065,'bark',6,.004)
                    for j in range(12):
                        th=j*2.4+e;w=d.rng.uniform(.038,.083)
                        off=.012+.0065*j
                        p1=(e,f,g-off)
                        p2=(e+cos(th)*w*.6,f+sin(th)*w*.6,g-off+.022)
                        p3=(e+cos(th)*w,f+sin(th)*w,g-off+.034)
                        x2,y2,z2=p2
                        p.mesh([p1,(x2-.027*sin(th),y2+.027*cos(th),z2-.004),p2,
                                (x2+.027*sin(th),y2-.027*cos(th),z2-.004),p3],
                             [(0,1,2),(0,2,3),(1,4,2),(2,4,3)],d.rng.choice(['leaf1','leaf2','leaf3']))
            else:
                for j in range(10):
                    th=j*2.401+i*.75;spread=d.rng.uniform(.069,.235)
                    height=.736-spread*1.67+d.rng.uniform(-.093,.149)
                    leaf(p,x0,y,z-.014,height,d.rng.uniform(.056,.119),th,spread,i+j*.13,
                         d.rng.choice(['leaf1','leaf2']))
        p.finish()
