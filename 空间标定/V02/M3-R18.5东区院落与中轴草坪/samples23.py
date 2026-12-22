from stage23 import *
def make():
 scans=[];r=read(QA/'广场与短路方案.json')
 for row in r['links']:
    key=row['id'][-3:];axis=geo('line'+key);l=axis.length
    def at(s):
        e=np.array(axis.interpolate(max(0.,s-.027)).coords[0]);f=np.array(axis.interpolate(min(s+.027,l)).coords[0])
        return (f-e)/np.linalg.norm(f-e)
    for d in (-.60,.0,.60):
        pts=[]
        for dist in np.arange(-.30,l+.34,.018):
            u=at(np.clip(dist,0,l));v=np.array([-u[1],u[0]])
            pts.append(np.array(axis.interpolate(np.clip(dist,0,l)).coords[0])+u*(dist-np.clip(dist,0,l))+v*d)
        scans.append(dict(tag=key,offset=d,xy=np.array(pts)))
 for yc in (7.2,8.4,9.6):
    # Traverse the curved mouth south of the lawn from the west lane to the east lane.
    t=np.arange(-20.28,22.84,.022)
    pts=np.c_[t,yc+.013*(t-.55)**2]
    scans.append(dict(tag='apron',offset=yc,xy=xy(pts)))
 for xc in (-1.25,0.,1.25):
    yy=np.arange(3.688,11.92,.017)
    scans.append(dict(tag='steps',offset=xc,xy=xy(np.c_[yy*0+xc,yy])))
 write(QA/'断面点位.json.gz',scans)
 # Grey-site audit uses measured slot indices and representative interior points. 
 shots=read(QA/'通用地表排查.json')['pixels']
 for sample in shots:
    u=Point(sample['xyz'][:2])
    sample['observed_protected']=bool(geo('protected').contains(u))
    sample['bed']=bool(geo('beds').contains(u))
 write(QA/'截图反查.json',shots)
if __name__=='__main__':make()
