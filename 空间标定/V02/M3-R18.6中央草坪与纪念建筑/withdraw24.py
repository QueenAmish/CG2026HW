import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from axis24 import *
import bmesh
target=active24(GREEN)
s=op(target)
old=np.load(WD24/'supports-pass1.npz')['delta']
passed=old<=.003
new=np.cumsum(passed)-1
ref=np.load(WD24/'vegetation.npz')['p']
stats=read(CHECK24/'群落落位.json')
tot=0
for ob in bpy.data.objects:
 if not str(cid(ob)).startswith('R186/PLANT/'):continue
 me=ob.data;indexes=np.empty(len(me.vertices),'i')
 me.attributes['r186_record'].data.foreach_get('value',indexes)
 remove=np.flatnonzero(~passed[indexes])
 if len(remove):
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[bm.verts[i]for i in remove],context='VERTS')
    bm.to_mesh(me);bm.free()
 keys=np.empty(len(me.vertices),'i')
 me.attributes['r186_record'].data.foreach_get('value',keys)
 me.attributes['r186_record'].data.foreach_set('value',new[keys].astype('i'))
 me.update()
 assert np.max(abs(xyz(ob)-ref[new[keys],:3]))<.00016
 stats['counts'][cid(ob)][0]=len(keys);ob['r186_count']=len(keys)
 tot+=len(keys)
assert tot==28041,tot
stats['plants']=tot
save24(target);write(CHECK24/'群落落位.json',stats);print('updated',tot,flush=True)
