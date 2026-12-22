import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
s=openfile(local)
h=Surface(s);g=groups(s)
out=[]
for o in s.objects:
 if o.type!='MESH':continue
 k=key(o);m=o.data
 if k in ('R186/AXIS/platform','R186/AXIS/paving','R186/AXIS/leaf','R186/AXIS/branches','R186/AXIS/poles'):
    vs=xyz(o)
    ed=np.empty((len(m.edges),2),'i');m.edges.foreach_get('vertices',ed.ravel())
    m.calc_loop_triangles();f=np.empty((len(m.loop_triangles),3),'i');m.loop_triangles.foreach_get('vertices',f.ravel());mi=np.empty(len(f),'i');m.loop_triangles.foreach_get('material_index',mi)
    np.savez(TMP/(k.split('/')[-1]+'.npz'),v=vs,e=ed,f=f,mi=mi,slots=np.array([q.name for q in m.materials]))
 if '林木'not in g.get(o,'')or m.polygons:continue
 v=xyz(o)
 if not (((v[:,0]>-25)&(v[:,0]<128)&(v[:,1]>-150)&(v[:,1]<116)).any()):continue
 attrs={}
 for a in m.attributes:
    if a.domain!='POINT'or a.name=='position'or a.name.startswith('.'):continue
    if a.data_type in ('FLOAT_VECTOR','FLOAT','INT','BOOLEAN'):
        ar=np.empty((len(a.data),3 if a.data_type=='FLOAT_VECTOR' else 1),dtype={'BOOLEAN':'?','INT':'i'}.get(a.data_type,'f'))
        a.data.foreach_get('vector'if ar.shape[1]==3 else 'value',ar.ravel());attrs[a.name]=ar
 mods=[q.node_group.name for q in o.modifiers if q.type=='NODES']
 out.append(dict(name=o.name,attrs=attrs,v=v,mods=mods))
dump(TMP/'field.json',out)
check=[]
for t in np.arange(-.66,.661,.03):
 rows=[]
 for u in np.arange(21.,21.88,.005):
    x,y=pxy(u,t);hits=h.hits(x,y)
    rows.append([u]+[max((q[0]for q in hits if q[1]==k),default=-99.)for k in ['soil','road','paving']])
 check.append([t,rows])
dump(TMP/'eastpass.json',check)
# Trace visible open space and the continuous stone course along the five stair nosings.
obj=next(o for o in s.objects if key(o)=='R186/AXIS/platform')
tree=BVHTree.FromObject(obj,h.dg)
inv=obj.matrix_world.inverted()
trace=[]
for u in np.arange(-.95,.96,.095):
 for t in np.arange(5.30,5.52,.005):
    p=P+u*E-t*N
    hits=[];start=19.23
    for _ in range(12):
        v,n,i,d=tree.ray_cast(inv@Vector((*p,start)),inv.to_3x3()@Vector((0,0,-1)),1.5)
        if v is None:break
        z=(obj.matrix_world@v).z
        if z<18.38:break
        hits.append([round(z,5),obj.data.polygons[i].material_index]);start=z-.0002
    trace.append([round(u,4),round(t,4),hits])
dump(TMP/'ting.json',trace)
note('done',len(out),len(check),len(trace))
