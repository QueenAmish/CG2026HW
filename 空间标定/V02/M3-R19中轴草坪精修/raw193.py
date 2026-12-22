from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base193 import *
from probe19 import *
s=openfile(prev);h=Surface(s);g=groups(s)
geo=[];lights=[];plants=[];parts=collections.defaultdict(list)
for o in s.objects:
 if o.get('r19_borrow')or o.hide_render:continue
 if o.type=='LIGHT':
    lights.append([o.name, list(o.matrix_world.translation),o.data.energy]);continue
 if o.type!='MESH':continue
 m=o.data
 if pid(o) in targets:
    parts[pid(o)].append([key(o),o.name,bounds(o),len(m.polygons),[q.name if q else '' for q in m.materials][:80]])
    continue
 if m.polygons and '地表与附属'in g.get(o,''):geo.append([key(o),o.name,bounds(o),len(m.polygons),[q.name if q else '' for q in m.materials]])
 if m.polygons or 'plant_scale'not in m.attributes:continue
 vals=m.attributes;v=xyz(o);active=np.ones(len(v),bool)
 for a in vals:
    if a.domain=='POINT' and ('hold'in a.name or 'guard'in a.name):
        b=np.empty(len(v),bool);a.data.foreach_get('value',b);active&=~b
 tag=[o.name,key(o),[m.node_group.name for m in o.modifiers if m.type=='NODES']]
 form=any(x in o.name for x in ['forked','broadleaf','open_canopy','dappled','林缘乔木','乔木 ·','树群 2','树组','行道树','棕榈'])or'乔木'in str(tag[2])or'林冠'in str(tag[2])
 a=np.empty((len(v),3),'f');vals['plant_scale'].data.foreach_get('vector',a.ravel())
 plants.append([tag,form,v,active.astype(int),a])
dump(cache/'plants.json',plants);dump(cache/'building.json',parts);dump(cache/'geo.json',geo);dump(cache/'lights.json',lights)
note('count',len(plants),len(geo),len(lights),len(parts))
points=[]
for a,b,c,d in regions:
 for x in range(int(a),int(c)+1,2):
    for y in range(int(b),int(d)+1,2):
        z,k,m,face,slot=h.hit(x+.031,y+.017,top=38.,low=5.)
        points.append((x,y,z,0 if k=='soil'else -1 if k=='missing'else 1,slot))
np.save(cache/'grid.npy',np.array(points,'f'))
note('survey',len(points))
for n in [5,7,14,43,67,96,98,135,136,139,288]:
 note('part',n,len(parts[n]),parts[n][0][0][:40])
