from pathlib import Path
import sys,math,random
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
def rows():
 # Independently registered planting lines at 309, 306, the west library entry and the south side of the chapel.
 return [
 ('12',162.48,-26.14,7.24,'fan',-.44,.21),('12',165.31,-25.1,6.17,'fan',.53,.34),
 ('12',171.3,-27.3,7.82,'fan',-.64,.21),('12',172.21,-27.31,6.56,'fan',.25,.16),
 ('12',177.22,-29.12,6.96,'fan',.56,.28),('12',181.37,-30.64,5.38,'fan',.4,-.05),
 ('12',156.7,-28.28,5.6,'fan',.18,-.45),
 ('04',155.8,74.5,11.8,'feather',.04,.14),('04',161.,73.22,12.9,'feather',.2,.36),('04',166.2,72.1,10.6,'feather',.26,-.12),
 ('04',152.25,56.74,12.5,'feather',-.22,-.36),('04',157.4,55.68,11.35,'feather',-.13,-.26),('04',162.74,54.38,12.96,'feather',.24,.21),
 ('09',7.14,-169.3,15.3,'feather',.11,.24),('09',12.06,-169.68,15.8,'feather',.28,.17),('09',17.56,-170.56,16.23,'feather',-.21,-.14),
 ('09',25.2,-172.17,15.86,'feather',-.21,.12),('09',30.5,-173.24,15.29,'feather',-.14,-.11),('09',36.1,-174.24,15.8,'feather',.23,.0)]
def beds():
 return [
 ('01',(-71.3,82.7),(-60.4,80.67),.85,'azalea'),
 ('01',(-84.,74.1),(-75.2,72.46),.92,'fern'),
 ('02',(-26.2,61.56),(1.5,57.5),1.02,'ferns'),
 ('02',(13.6,55.87),(24.7,54.),.88,'fern'),
 ('03',(-7.64,124.12),(11.,120.62),.76,'hedge'),
 ('03',(22.5,118.8),(41.,115.),.74,'hedge'),
 ('03',(103.83,108.09),(121.,105.3),1.3,'aralia'),
 ('03',(131.6,103.),(149.3,100.3),.98,'fern'),
 ('04',(155.1,73.45),(170.25,70.),2.83,'aralia'),
 ('04',(151.65,55.86),(165.31,52.74),2.53,'fern'),
 ('04',(255.,80.),(276.7,75.43),1.8,'hedge'),('04',(262.1,102.1),(278.22,98.42),1.82,'hedge'),
 ('05',(93.1,19.7),(109.5,16.46),.73,'fern'),
 ('05',(119.68,14.7),(141.5,10.25),.87,'aralia'),
 ('05',(157.44,2.9),(161.87,2.87),1.,'ferns'),('05',(200.,14.),(202.9,22.),1.38,'fern'),
 ('06',(-107.,-14.),(-95.71,-16.1),1.,'hedge'),
 ('06',(-88.48,-16.5),(-72.99,-19.4),1.03,'hedge'),
 ('06',(-61.,-14.36),(-49.02,-16.24),1.,'fern'),('06',(-40.,-18.21),(-23.,-21.45),1.,'fern'),
 ('07',(-96.69,-47.33),(-81.55,-50.17),1.34,'hedge'),
 ('07',(-99.9,-78.4),(-86.49,-81.3),1.15,'hedge'),
 ('07',(-128.,-77.12),(-108.83,-80.43),1.,'fern'),
 ('08',(-86.33,-173.67),(-73.86,-176.1),1.74,'aralia'),
 ('08',(-58.,-178.94),(-36.46,-182.18),1.47,'fern'),
 ('09',(9.42,-132.8),(12.52,-129.9),1.66,'fern'),
 ('09',(43.6,-144.23),(45.88,-154.24),1.22,'aralia'),
 ('10',(66.95,-128.74),(74.32,-130.1),1.12,'fern'),
 ('10',(81.4,-130.9),(86.,-131.45),1.16,'azalea'),
 ('10',(128.94,-149.33),(143.,-143.64),1.1,'fern'),
 ('10',(96.8,-197.8),(130.48,-194.2),1.27,'aralia'),
 ('11',(143.6,-106.05),(144.8,-111.03),1.56,'ferns'),
 ('11',(145.,-100.34),(145.91,-95.87),1.45,'fern'),
 ('11',(148.,-92.4),(152.,-92.81),1.,'hedge'),
 ('11',(80.27,-86.8),(81.1,-81.3),1.12,'fern'),
 ('11',(203.,-84.94),(204.7,-76.9),1.02,'fern'),
 ('12',(158.96,-33.8),(164.62,-34.85),.84,'aralia'),
 ('12',(176.87,-33.42),(182.71,-34.57),1.03,'hedge'),
 ('12',(178.32,-29.71),(187.35,-31.7),1.15,'fern'),
 ('13',(8.7,-103.8),(16.44,-63.35),.92,'ferns'),
 ('13',(82.15,1.53),(86.8,9.5),1.34,'ferns'),
 ('14',(46.22,82.94),(54.7,86.16),1.03,'fern'),('14',(78.56,92.67),(87.39,91.1),1.27,'fern')]
def placement(s):
 h=Surface(s);block=footprints(s);randoms=random.Random(1932783);U=randoms.uniform
 data=read(cache/'candidates.json')
 roads=np.concatenate([np.asarray(a['pts'])[:,:2]for a in read(TMP/'R192/routes192.json')])
 # Use local buckets for the nine saved walkways, including both bypasses.
 walk=collections.defaultdict(list)
 for x,y in roads:walk[math.floor(x/2),math.floor(y/2)].append((x,y))
 occupied=[r['position'][:2]for r in rec('旧锚点避让.json')['lamps']];palms=[];groups0=[];accepted=[];samples=[];herbs=collections.defaultdict(list);counts=collections.Counter()
 for item in read(cache/'geo.json'):
    if '灯'in item[1]:
        b=item[2];occupied.append([(b[0]+b[3])/2,(b[1]+b[4])/2])
 for r in read(cache/'plants.json'):
    if r[1]:occupied.extend(q[:2]for q,on in zip(r[2],r[3])if on)
 occupied.extend([q['base'][:2]for q in read(QA/'R192/树干与次枝对应.json').values()])
 def allow(x,y,rad,arb=False):
    if not within(x,y):return None
    i,j=math.floor(x/2),math.floor(y/2)
    if any((x-a)**2+(y-b)**2<(rad+.84)**2 for u in range(i-1,i+2)for v in range(j-1,j+2)for a,b in walk.get((u,v),[])):return None
    z,k,ob,ix,slot=h.hit(x,y,39.,5.)
    if k!='soil' or '接地与绿地'not in ob or block(x,y,z,3.1 if arb else 1.1):return None
    if any(x0 in s.objects[ob].data.materials[slot].name for x0 in ['paved','paving','road','Paving','Road','ivory','edge','石铺装缝底']):return None
    for a in range(8 if arb else 4):
        u=x+rad*math.cos(a*math.pi/(4 if arb else 2));v=y+rad*math.sin(a*math.pi/(4 if arb else 2))
        q0,k,*_=h.hit(u,v,z+.93,z-1.05)
        if k!='soil'or abs(q0-z)>.032+rad*.322 or (arb and block(u,v,q0,3.1)):return None
    return [float(x),float(y),float(z)]
 def seat(x0,y0,rad,avoid,reach):
    near=[(x,y)for x,y in occupied if (x-x0)**2+(y-y0)**2<(avoid+reach+2.)**2]
    for i in range(51):
        r=reach*math.sqrt(i/50.);x=x0+r*math.sin(2.4*i);y=y0+r*math.cos(2.4*i)
        if any((x-u)**2+(y-v)**2<avoid**2 for u,v in near):continue
        p=allow(x,y,rad,True)
        if p:occupied.append(p[:2]);return p
 for zone,x,y,ht,typ,dx,dy in rows():
    p=seat(x,y,.45,1.06,1.95)
    if p:palms.append([zone,p,ht,typ,dx,dy])
 for zone,x,y,sz,typ in data['groves']:
    p=seat(x,y,.82,2.71,2.5)
    if p:groups0.append([zone,p,sz,typ])
 for zone,x,y,idx,sz,aspect,az,variant,ht in data['trees']:
    p=seat(x,y,.73,3.75,1.85)
    if p:accepted.append([zone,p,idx,[sz*aspect,sz*.971,sz*U(.94,1.13)],az,variant,'tree'])
 note('timber',len(palms),len(groups0),len(accepted))
 def accept(zone,x,y,j,sz,aspect,az,variant,type0):
    r=.41 if j in [32,41,42,43]else .237
    a=int(x//.48);b=int(y//.48)
    if any((x-u)**2+(y-v)**2<(.84*r)**2 for i in [a-1,a,a+1]for k in [b-1,b,b+1]for u,v in herbs.get((i,k),())):return
    p=allow(x,y,r)
    if p:
        accepted.append([zone,p,j,[sz*aspect,sz*.97,sz*(.88 if j==43 else 1.)],az,variant,type0])
        herbs[a,b].append((x,y))
        counts[zone]+=1
 for zone,a,b,w,form in beds():
    d=np.array(b)-np.array(a);vec=np.array([-d[1],d[0]])/np.linalg.norm(d)
    for i in range(int(np.linalg.norm(d)*w*10.9)):
        t=U(0,1);off=U(-.5,.5)*w
        x,y=np.array(a)+t*d+vec*off
        j=43 if form=='hedge'and abs(off)<.38*w else randoms.choice([41,32,42]if form=='aralia'else [41,42,45]if form=='azalea'else[44,45,46,47,48,49])
        accept(zone,x,y,j,U(.65,.87)if j==43 else U(.52,1.07),U(.8,1.24),U(0.,6.28),randoms.randrange(3),form)
 for zone,x,y,j,sz,aspect,rot,v,other in data['low']:accept(zone,x,y,j,sz,aspect,rot,v,'shade')
 note('plants',len(accepted),counts)
 log('新增原位植被.json',dict(anchors=accepted,palms=palms,individuals=groups0,counts=counts))
if __name__=='__main__':
 s=openfile(prev);add_paving(s,collections.defaultdict(lambda:bpy.data.materials.new('neutral site')));placement(s)
