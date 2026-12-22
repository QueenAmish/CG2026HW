import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from work192 import *
s=openfile(buf/'轴线白审.blend')
h=Surface(s);r={}
for o in s.objects:
 if o.type!='MESH':continue
 if key(o).startswith('R188/537/')or key(o).startswith('R187/ENTRY')or ('园灯'in o.name and 43<=o.matrix_world.translation.x<=89):r[o.name]=bounds(o)
 if o.name in read(buf/'files.json'):
    note('lane',o.name,len(o.data.polygons))
 if o.name.startswith('E')and('地面道路'in o.name or '接地与绿地'in o.name):
    me=o.data;me.calc_loop_triangles();v=xyz(o)
    f=np.empty((len(me.loop_triangles),3),'i');me.loop_triangles.foreach_get('vertices',f.ravel());t=v[f]
    ix=(t[:,:,0].min(1)<27)&(t[:,:,0].max(1)>-96)&(t[:,:,1].min(1)<123)&(t[:,:,1].max(1)>52)
    if ix.any():np.savez_compressed(buf/('western-'+o.name[:9]+('rd'if '地面' in o.name else 'gr')+'.npz'),t=t[ix])
dump(buf/'westdetails.json',r)
for x0,y0,dx,dy,n in [(6.92,57.34,.198,.98,56),(-66.42,74.01,.194,.98,31)]:
 pts=[]
 for k in range(0,n*10):
    p=(x0+dx*k/10,y0+dy*k/10)
    z,a,o,i,j=h.hit(*p,20.4)
    if not pts or pts[-1][2]!=o:pts.append([k/10,round(z,3),o])
 note('west entry',x0,pts[:20])
dummy=[(0,-81),(-3.,-92),(-2.1,-49),(3.,-102),(1.7,4.6)]
for u,t in dummy:note('axis',u,t,h.hit(*axis(t,u))[:3])
note('col',len(r))
