"""Mesh-only acceptance of the footprint, terrain and step joins and the dormer envelope."""
import sys,bpy,math,json,numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
import audit as a
R=a.root
s=a.data('R17原位设计.json');b=a.data('骨架.json');M=a.data('model.json')
c=np.array(s['center']);B=np.array(s['basis'])
def world(x,y,z):
    return np.asarray([*(c+np.array([x,y])@B),z])
def ray(t,x,y,start=35,n=25):
    loc=t.ray_cast(world(x,y,start),(0,0,-1),n)[0]
    return None if loc is None else loc.z
def top(t,xyz):
    p=t.ray_cast(xyz,(0,0,-1),30)[0]
    return p.z if p is not None else None
bpy.ops.wm.open_mainfile(filepath=str(R/'model.blend'),load_ui=False);bpy.context.view_layer.update()
a.objects={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
a.coords={k:a.vertices(o)for k,o in a.objects.items()}
ref=a.bvh([k for k,o in a.objects.items() if o['role']=='site'])
cover=a.bvh([k for k,o in a.objects.items() if o['role']=='roof'])
deck=a.bvh([k for k,o in a.objects.items()if o['role']in ('floor','stair','platform')])
report={'model_sha256':a.digest(R/'model.blend'),'scene_sha256':a.digest(R/'scene.blend'),
        'ground_sha256':s['window_sha'],'map_surface':s['source']}
gaps=[];above=[];hits=0;body=0;dormers=0
for x in np.arange(-23.033,23.07,.156):
    y0=6.5 if abs(x)>=14.10 else 7.84716
    for y in np.arange(-y0+.063,y0-.035,.137):
        z=ray(cover,x,y,37.,12.)
        if z is None:gaps.append([x,y])
        else:hits+=1
        if min(abs(x-u) for u in (-4.794,0,4.794))<1.055 and 2.75<y<5.69:dormers+=1
        if abs(x)>22.676 or abs(y)>y0-.428 or (13.6<abs(x)<14.7 and abs(y)>6.):continue
        h=ray(ref,x,y,26.,14.)
        body+=1
        if h is not None and h>15.318+.003:above.append([x,y,h])
report['roof']=dict(covered=hits,missing=len(gaps),examples=gaps[:8],over_dormers=dormers)
report['basement']=dict(interior_stations=body,ground_intrusions=len(above),examples=above[:8],
     note='单体参照已经按墙芯切除地下体内地形，总图实际下沉体由装配复核。')
entries=[]
for k,path,station in [('N','contacts_R172.json',12.293),('E','contacts_R172_east.json',28.26)]:
    a0=a.data(path);w=a0['stair_width_m']*.5
    rows=[]
    for j,t in enumerate(np.linspace(-w+.069,w-.069,9)):
        line=[]
        for L in np.linspace(station+(.923 if k=='N' else 7.731),7.801 if k=='N' else 23.01,388):
            x,y=(t,L)if k=='N'else(L,.10+t)
            height=ray(deck,x,y,18.825,2.7)
            terrain=ray(ref,x,y,20.21,4.87)
            current=max(v for v in (height,terrain)if v is not None)
            line.append(current)
        steps=np.diff(line)
        rows.append(dict(max_step_m=max(steps),negative_delta_m=min(steps),threshold_m=line[-1]))
    entries.append(dict(name=k,stations=3492,side_and_centre=rows,first_step_z=a0['first_step_z_m']))
report['approach']=entries
aux=[]
for item in a.data('北侧辅助门槛.geojson')['features']:
    q=item['properties'];p=np.array(q['threshold_xyz'])
    t=np.array(q['tread_xyz'])
    outer=top(deck,[*(t[:2]-B[1]*.011),17.872])
    inner=top(deck,[*(p[:2]-B[1]*.089),17.872])
    leaves=[n for n in a.objects if n.startswith('north.core.B1.light.') and '.s'in n]
    nearby=[n for n in leaves if np.linalg.norm(a.coords[n][:,:2].mean(0)-p[:2])<2.1]
    bottoms=[float(a.coords[n][:,2].min())for n in nearby]
    aux.append(dict(corner=q['corner'],inside=inner,outside=outer,clearance_to_outer=min(bottoms)-outer,
             clearance_to_sill=min(bottoms)-inner,leaf_count=len(nearby),rings=q['grade_9_m']))
report['auxiliary']=aux
report['passed']=bool(not gaps and not above and all(r['leaf_count']==2 and r['clearance_to_sill']>.009 and
    r['clearance_to_outer']>.009 for r in aux) and all(.095<t['max_step_m']<.21 and abs(t['threshold_m']-18.676)<.01 for u in entries for t in u['side_and_centre']))
print(report['roof'],report['basement'],report['auxiliary'],report['passed'])
(R/'屋面与接地复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
assert report['passed']
