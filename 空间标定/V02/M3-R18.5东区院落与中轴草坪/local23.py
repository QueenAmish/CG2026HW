import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from stands23 import isolate
def edit(i):
 p=path23(i);s=op(p)
 roots=np.array([r['center'] for r in read(QA/'弧边原推定树.json')])
 rec=[]
 for ob in list(s.objects):
    if ob.library or ob.type!='MESH'or ob.hide_render or ob.get('r17_garden_role')!='tree_point_instances':continue
    points=xyz(ob)
    dist=np.linalg.norm(points[:,None]-roots[None],axis=2)
    ix=np.flatnonzero(dist.min(1)<.05)
    if not len(ix):continue
    print(ob.name,list(ix),flush=True)
    if not ob.get('r185_removed_axis'):
        assert not ob.data.attributes.get('r185_hold')
        n=isolate(ob,ix,False)
        ob.modifiers[0].name='怀士堂弧线 · 显示层避让'
        ob['r185_removed_axis']=n
    rec.append(dict(obj=ob.name,count=len(ix),index=ix.tolist(),base=points[ix].tolist()))
 assert sum(q['count']for q in rec)==2,(i,rec)
 host=next(o for o in s.objects if cid(o)=='R171/TURF/DISPERSION')
 g=next(m.node_group for m in host.modifiers if m.type=='NODES'and m.node_group.get('r182_avoid'))
 for u in g.nodes:
    if u.bl_idname!='GeometryNodeObjectInfo':continue
    ob=u.inputs['Object'].default_value
    if not ob or cid(ob)!='R185/MASK/short/0':continue
    d=np.load(WORK/'exclude0.npz');me=ob.data
    me.clear_geometry();me.from_pydata(d['v'].tolist(),[],d['f'].tolist());me.update()
 s.view_layers[0].update()
 write(QA/('弧边清理%d.json'%i),rec)
 save23(p);print('arc saved',i,flush=True)
if __name__=='__main__':
 for i in sys.argv[sys.argv.index('--')+1:]:edit(int(i))
