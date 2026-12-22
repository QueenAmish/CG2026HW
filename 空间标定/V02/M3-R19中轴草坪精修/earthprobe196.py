import bpy,numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context196 import *
s=openfile(prior195);h=Surface(s);obs=[];trees=[];posts=[];mapping=groups(s)
for ix,(o,k,b,_) in enumerate(h.sources):
    if not intersects(b,[44,-215,225,-50]) and not intersects(b,[-131,-115,-73,-72]):continue
    if k=='soil'or k=='road':
        ob=o;m=ob.data
        if not len(m.polygons):continue
        if any(t in o.name for t in ('树','井','灯','柱','标志','桶')):continue
        m.calc_loop_triangles();v=xyz(o);f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel());p=np.empty(len(f),'i');m.loop_triangles.foreach_get('polygon_index',p)
        np.savez(temp196/f'map{ix}.npz',v=v,f=f,p=p)
        obs.append([ix,o.name,k,b,len(m.polygons),len(f)])
for ob in s.objects:
    if ob.type=='EMPTY':
        posts.append([ob.name,tuple(ob.matrix_world.translation),'instance']);continue
    if ob.type!='MESH' or ob.hide_render:continue
    if ob.data.polygons:
        if any(t in ob.name for t in ('路灯','园灯','悬臂灯','长凳','路牌','树池','杆'))and not pid(ob):
            v=xyz(ob);pt=v[v[:,2]<v[:,2].min()+.04].mean(0)
            posts.append([ob.name,pt,'station'])
        continue
    if 'plant_scale'not in ob.data.attributes:continue
    if not any(x in ob.name for x in ('broadleaf','open_canopy','small_dappled','fig_forked','林缘乔木','上层林冠')):continue
    v=xyz(ob);a=np.empty((len(v),3),'f');ob.data.attributes['plant_scale'].data.foreach_get('vector',a.ravel())
    for j,pos in enumerate(v):trees.append([ob.name,j,pos,a[j]])
dump(temp196/'soil.json',obs);dump(temp196/'posts.json',posts);dump(temp196/'trees.json',trees)
for n,x0,y0,x1,y1 in [(80,-20,-13,5,18),(89,-15,-11,13,19),(91,-24,-18,26,24),(81,-24,-17,28,23),(124,-18,-9,65,35)]:
    m=frames[n];r=[]
    for a in np.arange(x0,x1,.5):
        row=[]
        for b in np.arange(y0,y1,.5):
            x,y=m.xy(a,b);z,k,nm,*_=h.hit(x,y,29,11)
            row.append([round(z,4),k[0]])
        r.append(row)
    dump(temp196/f'terrain{n}.json',dict(x=x0,y=y0,grid=r))
    note(n,len(r))
