import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from land20 import *
def result():
 s=op(ROAD20)
 out=TMP/'saved';out.mkdir(exist_ok=True)
 count={};details=[];caps={};beds=[];profile=[]
 for o in s.objects:
    key=str(cid(o))
    if not key.startswith('R182/'):continue
    me=o.data
    v=xyz(o);assert np.isfinite(v).all()
    me.calc_loop_triangles();t=np.empty((len(me.loop_triangles),3),'i');me.loop_triangles.foreach_get('vertices',t.ravel())
    count[key]=len(t)
    if key.startswith('R182/FLAGS'):
        faces=int(o['top_count']);p=v[t[:faces]]
        path=out/(key.split('/')[2]+'_'+key.split('/')[-1]+'.npz')
        f=np.empty(len(me.polygons),'i');me.attributes['r182_flag_id'].data.foreach_get('value',f)
        np.savez_compressed(path,t=p.astype('f'),offset=o['r182_offset'],base=o['carrier_id'],unit=f[:faces])
    if key.startswith('R182/CONTACT'):
        n=len(v)//2;assert n*2==len(v)
        np.save(out/(key.split('/')[-1]+'.npy'),v)
    if key.startswith('R182/STREET'):
        spec=read(QC/'校道设施落位.json')[int(key.split('/')[-1])-1]
        assert spec['kind']==o['r182_category']
        z=v[:,2]-(v[:,:2]-spec['xy'])@np.array(spec['plane'])[:2]-spec['plane'][2]
        minimum=float(z.min())
        assert min(z)<-.013 and max(z)>.005
        contact=v[z<=minimum+.001]
        detail=dict(key=key,category=spec['kind'],lo=v.min(0),hi=v.max(0),min=minimum,foot=contact.tolist(),index=spec['id'])
        details.append(detail)
        assert len(contact)>=3
    if key=='R182/BEDS/NORTH':np.savez_compressed(out/'north.npz',v=v,t=t)
    if key.startswith('R182/BEDS/edge'):
        assert len(v)%6==0
        vv=v.reshape(-1,6,3)
        np.save(out/(key.split('/')[-1]+'.npy'),vv)
 print(len(count),'fresh',len(details),flush=True)
 write(out/'components.json',count);write(out/'street.json.gz',details)
 s=op(GROVE20);a=[];idx=[];profiles={}
 for o in s.objects:
    if not cid(o).startswith('R182/PLANT'):continue
    p=xyz(o);n=len(p)
    m=np.empty(n,'i');o.data.attributes['r182_id'].data.foreach_get('value',m)
    a.extend(p);idx.extend(m)
    profiles[cid(o)]=[o.name,n]
 assert sorted(idx)==list(range(len(idx)))
 np.save(out/'points.npy',np.array(a)[np.argsort(idx)])
 write(out/'plants.json',profiles)
 print(len(idx),'accepted points',flush=True)
if __name__=='__main__':result()
