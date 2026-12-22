"""Clip the four main slopes, high south gable, two hipped lanterns, and two short attic lights in plan."""
from align536 import *
import os
for key in ('OMP_NUM_THREADS','OPENBLAS_NUM_THREADS','MKL_NUM_THREADS'):os.environ[key]='1'
import numpy as np
import shapely as sh
from shapely.geometry import box,Polygon,LineString
import gzip
R=35.37;K=18.108;X0=27.938;Y0=9.826;rise=R-EAVES;pitch=rise/Y0
tops=[];additions=[];ledges=[]
def face(key,points,a,b,c,scope):
    poly=Polygon(points)
    assert poly.is_valid
    scope.append(dict(key=key,p=poly,H=np.array([a,b,c])))
def hipped(group,key,rect,cap,z,z1):
    l,r,s,n=rect;x,u,y,v=cap
    for suffix,p,a,b,c in [
        ('south',[(l,s),(r,s),(u,y),(x,y)],0.,(z1-z)/(y-s),z-(z1-z)*s/(y-s)),
        ('north',[(l,n),(x,v),(u,v),(r,n)],0.,(z1-z)/(v-n),z-(z1-z)*n/(v-n)),
        ('east',[(r,s),(r,n),(u,v),(u,y)],(z1-z)/(u-r),0.,z-(z1-z)*r/(u-r)),
        ('west',[(l,s),(x,y),(x,v),(l,n)],(z1-z)/(x-l),0.,z-(z1-z)*l/(x-l))]:
        face(key+'.'+suffix,p,a,b,c,group)
    if v>y:face(key+'.platform',[(x,y),(u,y),(u,v),(x,v)],0.,0.,z1,group)
def gable(key,x,w,y,back,z,peak):
    for side in (-1,1):
        u=x+w*side;a=(z-peak)/(w*side)
        face(key+('.west'if side<0 else'.east'),[(x,y),(u,y),(u,back),(x,back)],a,0.,peak-a*x,additions)
def above(a,b):
    diff=a['H']-b['H'];nx,ny,d=diff
    p=np.array([nx,ny]);n=np.linalg.norm(p)
    x0=-d*p/(n*n);u=p/n;v=np.array([-u[1],u[0]])
    t=Polygon([x0+v*150,x0-v*150,x0-v*150+u*250,x0+v*150+u*250])
    return a['p'].intersection(b['p']).intersection(t)
def parts(poly):
    for g in sh.get_parts(poly):
        if g.geom_type=='Polygon'and g.area>.000001:yield g
def points(poly):
    return np.round(np.array(poly.exterior.coords[:-1]),7).tolist()
def prepare():
    hipped(tops,'main',(-X0,X0,-Y0,Y0),(-K,K,0.,0.),EAVES,R)
    for sign,label in [(-1,'W'),(1,'E')]:
        u=12.177*sign
        hipped(additions,'attic.'+label,(u-6.281,u+6.281,-7.396,-.46),(u-3.402,u+3.402,-4.782,-3.409),34.015,35.367)
        gable('lantern.'+label,2.053*sign,.858,-4.353,-.15,34.474,34.93)
    gable('south.gable',0.,3.476,-Y,-.15,32.003,33.895)
    # The lower canopy is independent, with mitred hip corners and clipped centre at the stair lights.
    hipped(ledges,'lower',(-27.523,27.523,-9.531,9.531),(-X,X,-Y,Y),22.107,22.811)
    ledges[:]=[t for t in ledges if not t['key'].endswith('platform')]
    result=[];checks=[];all_tiles=0;bounds=[]
    for o in [*adds(tops,additions),*ledges]:
        h=o['H'];p=o['p'];label=o['key']
        if label.startswith('attic.')and label.endswith('platform'):
            for sign in [-1.,1.]:
                for centre in (10.011,14.343):p=p.difference(box(sign*centre-.438,-4.501,sign*centre+.438,-3.764))
        if label=='lower.south':p=p.difference(box(-3.39,-10.,3.39,-7.91))
        if label=='main.south':
            p=p.difference(Polygon([(-3.476,-Y),(3.476,-Y),(1.553,-Y0),(-1.553,-Y0)]))
        p=sh.set_precision(p,1.e-6);tiles=[];tri=[];eaves=[]
        for cap in parts(p):
            for f in sh.get_parts(sh.constrained_delaunay_triangles(cap)):
                if f.area>1.e-8:tri.append(points(f))
            if label.startswith('main.'):checks.append(cap)
            elif not label.startswith('lower.'):checks.append(cap)
            if not label.endswith('.platform'):
                dim=0 if abs(h[1])>.0001 else 1
                lo=cap.bounds[dim];hi=cap.bounds[dim+2]
                pitch=.241 if label.startswith('lower.')else .229
                n=round((hi-lo)/pitch)
                for i in range(n):
                    pos=lo+(hi-lo)*(i+.5)/n
                    seg=LineString([(pos,-48),(pos,48)]) if dim==0 else LineString([(-48,pos),(48,pos)])
                    # Trim each convex row to the narrowest end of its width, leaving the hip cover in front.
                    for piece in sh.get_parts(cap.intersection(seg)):
                        if piece.geom_type!='LineString'or piece.length<.145:continue
                        u,v=list(piece.coords)[0],list(piece.coords)[-1]
                        if np.dot(u,h[:2])>np.dot(v,h[:2]):u,v=v,u
                        length=math.dist(u,v)
                        tiles.append([*u,*v]);all_tiles+=1
        assert tri,(label,p)
        result.append(dict(key=label,slope=h.tolist(),tri=tri,runs=tiles))
    summary=sh.union_all(checks)
    print('roof pieces, runs, uncovered area at 4 chimney penetrations:',len(result),all_tiles,X0*Y0*4-summary.area)
    assert abs((X0*Y0*4-summary.area)-4*.876*.737-(3.476+1.553)*(Y0-Y))<.0005
    with gzip.GzipFile(filename=str(HERE/'屋面分水线.json.gz'),mode='wb',mtime=0)as stream:
        stream.write(json.dumps(result,separators=(',',':')).encode())
def adds(tops,additions):
    # Preserve original plane domains for the intersection calculation. The active slopes
    # meet on the same surveyed-coordinate valley, without doubled roof panels.
    recess={o['key']:[]for o in tops}
    for a in additions:
        above_base=[]
        for b in tops:
            if not a['p'].intersects(b['p']):continue
            p=above(a,b)
            if p.is_empty:continue
            above_base.append(p);recess[b['key']].append(p)
        region=sh.union_all(above_base)
        for c in additions:
            if c['key'].split('.')[0]==a['key'].split('.')[0]:continue
            if a['p'].intersection(c['p']).area>0:region=region.difference(above(c,a))
        yield dict(a,p=region)
    for o in tops:yield dict(o,p=o['p'].difference(sh.union_all(recess[o['key']])))
if __name__=='__main__':prepare()
