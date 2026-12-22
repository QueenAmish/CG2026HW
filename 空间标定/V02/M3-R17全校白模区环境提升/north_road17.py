"""Re-open numerical contact skin, compare along/cross slopes at the same route stations."""
from north_solve17 import *
def surface(rec,data,out):
    triangles=[]
    for name,row in rec.items():
        if not row['top']:continue
        v,f,ids=near_surface(data,name)
        keep=out[name+'keep'][ids]
        triangles.append(v[f[ids[keep]]])
        if name+'w' in out:triangles.append(out[name+'w'][out[name+'g']])
    return Mesh(np.concatenate(triangles))
def controls(geo,area):
    for row in geo['roads']:
        line=shape(row['geometry_local'])
        line=line.intersection(area)
        if line.length<4:continue
        for L in sh.get_parts(line):
            if L.length<4:continue
            s=np.linspace(.75,L.length-.75,round(L.length*2))
            ctr=sh.get_coordinates(sh.line_interpolate_point(L,s))
            t=sh.get_coordinates(sh.line_interpolate_point(L,s+.7))-sh.get_coordinates(sh.line_interpolate_point(L,s-.7))
            t=t/np.linalg.norm(t,axis=1)[:,None]
            n=t[:,[1,0]];n[:,0]*=-1
            yield row['osm_id'],s,ctr,n
def dump(old,new,geo,shore,mode='terrain'):
    checks=[]
    for code,s,pt,n in controls(geo,shore.buffer(32.6)):
        complete=[]
        for src in (old,new):
            left=src.sample(pt+n*.78)[0];right=src.sample(pt-n*.78)[0];z=src.sample(pt)[0]
            with np.errstate(invalid='ignore',divide='ignore'):
                lng=np.abs(np.gradient(z,s));cross=np.abs(left-right)/1.56
                both=np.maximum(lng,cross)
            same=np.isfinite(lng)&np.isfinite(cross)
            if not same.any(): continue
            a=both.copy();a[~same]=-1.
            j=int(np.argmax(a))
            complete.append(dict(probed=len(s),valid=int(same.sum()),cross=np.quantile(cross[same],[.5,.95,1]),long=np.quantile(lng[same],[.5,.95,1]),critical_xy=pt[j],z=z[j]))
        if len(complete)==2:
            checks.append(dict(id=code,prior=complete[0],update=complete[1]))
            x,y=complete
            print(code,'C',np.round(x['cross'][1:],3),np.round(y['cross'][1:],3),'L',np.round(x['long'][1:],3),np.round(y['long'][1:],3),'top',np.round(y['critical_xy'],1),'N',y['valid'],'/',y['probed'])
    write(D/('中心及两侧通行_'+mode+'.json'),checks)
if __name__=='__main__':
    geo,rec,data,shore,wet,locks=setup();reg,roads=gathers(data,rec)
    d={};f=np.load(D/'地表转接.npz');d={k:f[k]for k in f.files}
    z=surface(rec,data,d)
    dump(reg,z,geo,shore)
