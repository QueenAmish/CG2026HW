from pathlib import Path
import sys,bpy,json,numpy as np,hashlib
sys.path.insert(0,str(Path(__file__).resolve().parent))
from probe19 import *
from context196 import *
sys.path.insert(0,str(batch.parent/'共享'))
import check_model,check_link
B=batch.parent/'批次32'
def fingerprint(o):
 m=o.data;h=hashlib.sha256()
 for a,attr,size,dtype in [(m.vertices,'co',3,'f'),(m.loops,'vertex_index',1,'i'),(m.polygons,'loop_start',1,'i'),(m.polygons,'material_index',1,'i')]:
    t=np.empty(len(a)*size,dtype);a.foreach_get(attr,t);h.update(t)
 h.update(repr((np.asarray(o.matrix_world).round(7).tolist(),[m.name if m else "" for m in o.data.materials],[(v.type,getattr(v,'width',0))for v in o.modifiers])).encode('utf8'))
 return h.hexdigest()
def inventory(n):
 return {key(o):[fingerprint(o),o.name,o.get('role'),bounds(o),[m.name if m else "" for m in o.data.materials],o.get('integration_context_only',False),o.get('walk_role')]for o in bpy.data.collections['Campus_Model'].all_objects if o.type=='MESH'}
def one(n,full=False):
 path=next(B.glob(f'{n:06d}*'));old=source(n);sig=sha(path/'model.blend');openfile(old/'model.blend');before=inventory(n)
 stats=check_model.validate(path,not full);after=inventory(n);assert len(after)==stats['components']and sha(path/'model.blend')==sig
 diff=[k for k in after if k in before and after[k][0]!=before[k][0]]
 plus=[k for k in after if k not in before];minus=[k for k in before if k not in after]
 out=dict(old=sha(old/'model.blend'),hash=sig,change=diff,add=plus,removed=minus,info=after,white=stats)
 note(n,len(diff),len(plus),len(minus));dump(temp196/f'diff{n}.json',out)
 if full:dump(path/'主审回读.json',stats)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 ns=[int(i) for i in args if i.isdigit()]or [80,81,89,91,124]
 for n in ns:one(n,'full'in args)
 if 'full'in args:journal('五栋独立追加',check_link.test([next(B.glob(f'{i:06d}*'))for i in ns]+[source(115)]))
