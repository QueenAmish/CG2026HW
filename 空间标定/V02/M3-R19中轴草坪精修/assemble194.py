from pathlib import Path
import sys,bpy,math,numpy as np,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from center194 import *
from terrain194 import cut,weeds,paths
from finish194 import apply,library,finish
from touch193 import group,make,key,Surface,note,xyz,bounds
B=D.parent/'全校高精度白模/批次31'
numbers={80:'279 护养院',81:'501 原第四寄宿舍',89:'304 美臣屋二号',91:'305 希伦高屋',115:'306 黑石屋',124:'277 校医院'}
def add(s,p,k,label):
 with bpy.data.libraries.load(str(p),link=False)as (src,to):
    assert k in src.collections,(k,p)
    to.collections=[k]
 c=to.collections[0];s.collection.children.link(c);c.name=label
 return c
def integrate(s):
 removed=[o for o in s.objects if pid(o)in numbers]
 old=[o.name for o in removed];bpy.data.batch_remove(ids=removed)
 note('removed',old)
 grade=cut(s);cleared=weeds(s);s.view_layers[0].update()
 col=group(s,'R19.4 · 地表与附属 · 原位接路')
 links=paths(s,col)
 tree=add(s,job/'trees194.blend','R19.4 · 西阶与黑石屋实景树','R19.4 · 西阶与黑石屋实景树')
 note('trees',len(tree.all_objects))
 stairs=library(s)
 assets=[];applied=set()
 for n,title in numbers.items():
    d=next(B.glob(f'{n:06d}*'));p=d/'model.blend';sig=sha(p);m=read(d/'model.json')
    c=add(s,p,'Campus_Model','R19.4 · '+title)
    omit=[];room=set()
    for o in list(c.all_objects):
        if o.type!='MESH':continue
        if o.get('integration_context_only')or key(o)in ['080-R19-Wall-foot','BS-site','wall-foot-sampled-drainage-strip']or (n==81 and o.get('role')=='site'):
            omit.append(o);continue
        assert pid(o)==n
        o['r194_unit']=n
        if o.get('room_id'):room.add(o['room_id'])
        if o.data not in applied:apply(o,n);applied.add(o.data)
    hiding=[key(o) for o in omit]
    if omit:bpy.data.batch_remove(ids=omit)
    s.view_layers[0].update()
    count=len([o for o in c.all_objects if o.type=='MESH'])
    assert sig==sha(p)
    assets.append(dict(id=n,name=title,hash=sig,excluded=hiding,collection=c.name,meshes=count,rooms=len(m['rooms']),furnished=len(room),levels=m['levels']))
    note('append',title,count,hiding)
 return dict(source=sha(original),previous_mesh=old,assets=assets,anchor_clearance=cleared,terrain=grade,links=links,library=stairs)
if __name__=='__main__':
 s=openfile(original)
 stats=integrate(s);s.name='中轴六栋 · R19.4'
 s['R19_stage']='R19.4 · 核心片区完整楼宇'
 s.view_layers[0].update()
 auditlog('接入过程',stats)
 note('append libraries',[(b.name,b.users)for b in bpy.data.libraries])
 bpy.data.orphans_purge(do_recursive=True);s.view_layers[0].update()
 note('final links',[(b.name,b.users)for b in bpy.data.libraries])
 interim=job/'union.blend'
 save(interim);stats['sha']=sha(interim);auditlog('接入过程',stats)
 note('final',stats['sha'])
