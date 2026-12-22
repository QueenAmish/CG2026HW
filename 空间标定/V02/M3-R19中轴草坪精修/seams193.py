from pathlib import Path
import sys,math,bpy,numpy as np,collections
sys.path.insert(0,str(Path(__file__).resolve().parent))
from touch193 import *
def assess():
 s=openfile(dest);h=Surface(s);report=rec('主审回读.json')
 assert report['sha']==sha(dest)
 paths={r['title']:r for r in rec('场地分区.json')}
 results={}
 for name,item in paths.items():
    ob=s.objects[name];me=ob.data;me.calc_loop_triangles()
    v=xyz(ob)
    f=np.empty((len(me.loop_triangles),3),'i');me.loop_triangles.foreach_get('vertices',f.ravel())
    tris=v[f];n=np.cross(tris[:,1]-tris[:,0],tris[:,2]-tris[:,0])
    ok=n[:,2]>1.e-8
    q=tris[ok].mean(axis=1)
    highest=0;delta=0;unsupported=[];interior=0;too_far=0
    for x,y,z in q:
        above=h.hits(x,y,z+.095,z-.205)
        first=next((a for a in above if a[2]!=name),None)
        # A sliver less than 1 mm across can be below the adjacent road. Count and report it separately.
        if first and first[0]>z+.0002:interior+=1
        if first is None:unsupported.append([x,y,z]);continue
        lift=z-first[0]
        if lift>.03:too_far+=1
        delta=max(delta,abs(lift));highest=max(highest,lift)
    probes=report['paving'][name]['sample'];recheck=[]
    for x,y,z,_ in probes:
        a=[r for r in h.hits(x,y,z+.12,z-.19)if r[2]!=name]
        recheck.append(dict(point=[x,y,z],support=a[:3],dz_m=None if not a else z-a[0][0]))
    results[name]=dict(triangle_count=len(q),within_neighbor=interior,no_hit=len(unsupported),max_positive_lift_m=float(highest),max_abs_m=float(delta),over_limit=too_far,missing_examples=unsupported[:5],original_misses=recheck)
    note(name,len(q),interior,len(unsupported),too_far,round(highest,5))
 log('铺装三角面复核.json',dict(sha=report['sha'],surfaces=results,method='Saved mesh, upward triangle centroids. Rays start 95 mm above surface and omit the inspected object. Neighbor cover reported separately.'))
 # Confirm the surface immediately in front of the step at the original visible crack.
 out=[]
 for tag,points in [('马丁堂南阶',[(114.63-.98*1.85+.98*i*.025,16.55+.199*1.85-.199*i*.025+d)for d in [.016,.126,.213]for i in range(149)]),('黑石屋西门',[(129.4+t*17.2,-100.57-t*2.59+side)for t in np.linspace(.065,1.,340)for side in [-.57,0,.57]])]:
    rows=[]
    for x,y in points:
        a=h.hit(x,y,24.,14.);rows.append([x,y,*a[:3]])
    misses=[q for q in rows if q[3]in ('soil','missing')]
    out.append(dict(name=tag,count=len(rows),exceptions=misses,hosts=collections.Counter(p[-1]for p in rows)))
 log('入口修补复验.json',out)
 note('thresholds',[(o['count'],len(o['exceptions']))for o in out])
if __name__=='__main__':assess()
