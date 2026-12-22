"""Independent checks of the 338 assembly, map and stair joints.
Usage: blender -b --factory-startup --disable-autoexec -t 2 -P craft/probe338.py -- 46
No import of building-generation code, no modifications to the input files.
"""
import sys,json,hashlib,math
from pathlib import Path
import numpy as np,bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
import audit as a
R=a.root
read=a.data
M=read('model.json');site=read('R17原位设计.json');mapdata=read('总图实面_R172.json')
A=np.array(site['basis']);C=np.array(site['center']);H=24.7;Z=24.573
def world(x,y,z):return [*(np.array([x,y])@A+C),z]
def local(xyz):return [*((np.array(xyz[:2])-C)@A.T),xyz[2]]
def bv(tris):
    return BVHTree.FromPolygons(tris.reshape((-1,3)).tolist(),
                           np.arange(len(tris)*3).reshape((-1,3)).tolist(),all_triangles=True)
def h(tree,pt,up=False,n=17):
    q=tree.ray_cast(pt,(0,0,1) if up else (0,0,-1),n)[0]
    return None if q is None else q.z
def ground(x,y):return h(land,world(x,y,32))
def info():
    return {'model_sha256':a.digest(R/'model.blend'),'scene_sha256':a.digest(R/'scene.blend'),
        'ground_sha256':mapdata['sha256'],'map_scene_sha256':mapdata['scene'],
        'inputs':{v:a.digest(R/v) for v in ['contacts_R172.json','院台外廓与南坡控制.json','地下层墙芯裁地.geojson',
             '院台及南侧控制.geojson','建筑与入口外廓.geojson','R17场地窗口.npz']},
        'scope':'禁脚本重开 mesh，沿 V01 世界 Z 轴。采用独立 R17.2 总图读回地形和专用铺装，建筑本身未替换输入。'}
def truss():
    t=[];reaction=[];gaps=[]
    for j in range(3):
        key='gallery.truss.'+str(j);o=a.objects[key]
        seats=np.array(o['seats_xyz']).reshape(-1,3)
        k=a.specific(key)
        for q in seats:
            lower=h(a.specific('gallery.corbel.'+str(j)),q+[0,0,.042])
            upper=h(k,q-[0,0,.05],True)
            t.append(dict(key=key,xyz=q.tolist(),gap=upper-lower))
        x=local(seats[0])[0]
        for y in [2.011,3.305,4.494,5.665,6.949]:
            top=h(k,world(x,y,30.2))
            bottom=h(a.specific('gallery.purlins'),world(x,y,27.7),True)
            reaction.append(dict(key=key,xy=[x,y],signed_gap=None if not (bottom and top) else bottom-top))
    for x in np.linspace(-6.388,6.388,58):
        for y in [2.01,3.306,4.494,5.665,6.949]:
            bottom=h(a.specific('gallery.rafters'),world(x,y,27.55),True)
            top=h(a.specific('gallery.purlins'),world(x,y,30))
            if bottom and top:gaps.append(bottom-top)
    return dict(seats=t,upper_to_purlin=reaction,purlin_to_rafter_samples=len(gaps),
             purlin_to_rafter_signed_range_m=[min(gaps),max(gaps)])
def chairs():
    keys=[k for k in a.objects if k.startswith(('L1.meeting.seat.','L1.meeting.wallseat.','L1.meeting.end.'))]
    gaps=[];floor=a.specific('gallery.floor')
    for k in keys:
        vs=a.coords[k]
        # Four lower heel faces per chair. Read positions back from actual vertices.
        low=vs[vs[:,2] < H+.0003]
        assert len(low)==16,(k,len(low))
        for q in low.reshape(4,4,3).mean(1):
            z=h(floor,q+[0,0,.03])
            gaps.append(abs(q[2]-z))
    return dict(chairs=len(keys),foot_checks=len(gaps),max_gap_m=max(gaps))
def perimeter():
    walls=a.bvh([k for k,o in a.objects.items() if o['role']=='wall' or k in ('foot.special','sole.L1','sole.B1','east.arch')])
    counts=[];miss=[];errors=[];zc=[]
    edges=site['world_walls']['coordinates'][0]
    for i,(a0,b0) in enumerate(zip(edges,edges[1:])):
        p=np.array(a0);q=np.array(b0);e=q-p
        distance=np.linalg.norm(e);norm=np.array([e[1],-e[0]])/distance
        num=1+math.ceil(distance/.049)
        for t in np.linspace(.0015,.9985,num):
            xy=p+e*t+.02*norm
            surface=h(land,[*xy,32.])
            assert surface is not None
            zc.append(surface)
            res=walls.ray_cast([*xy,surface+.012],[*(-norm),0],.115)
            if not res[0]:
                miss.append(dict(index=i,xy=xy.tolist(),z=surface))
            else:errors.append(abs(res[-1]-.02))
        counts.append(num)
    return dict(sample_count=sum(counts),edge_count=len(counts),stations=counts,range_z=[min(zc),max(zc)],
          max_xy_offset_error_m=max(errors),missing_count=len(miss),missing=miss[:16])
def grade():
    # Explicitly screen inhabited interior and court. X,Y rectangles exclude wall cores.
    stations={'B1':[(-11.817,-6.765,-.987,7.021,20.454)],'L1':[(-11.805,-6.765,-4.809,1.117,H),
          (-8.723,-6.774,1.221,7.022,H),(-6.277,6.276,1.947,7.024,H),(6.766,11.795,-4.787,7.025,H),
          (9.149,11.798,-7.029,-5.233,H),(-11.797,-9.143,-7.009,-5.223,H)],
      'court':[(-6.329,6.329,-5.157,1.495,Z),(-8.706,8.706,-7.374,-5.229,Z)]}
    rows={}
    for k,boxes in stations.items():
        clearance=[];blanks=[]
        for x0,x1,y0,y1,z in boxes:
            for x in np.linspace(x0,x1,math.ceil((x1-x0)/.127)+1):
                for y in np.linspace(y0,y1,math.ceil((y1-y0)/.127)+1):
                    alt=ground(x,y)
                    if alt is None:blanks.append([x,y])
                    else:clearance.append(z-alt)
        rows[k]=dict(stations=len(clearance),no_hit=len(blanks),min_floor_to_map_clearance=min(clearance),
            above_finished_floor=sum(v<-.001 for v in clearance))
    edge=[]
    for x in np.linspace(-8.756+.022,8.756-.022,61):
        z=ground(x,-7.461)
        cap=h(a.specific('courtyard.south_return'),world(x,-7.413,25.35))
        tread=h(a.specific('courtyard.outer'),world(x,-7.214,25.35))
        edge.append(dict(x=x,map_z=z,cap_z=cap,paving_z=tread,
               loss_to_paving_m=Z-z,loss_to_coping_m=cap-z))
    return dict(floors=rows,south_edge=edge,south_reading='草面距南边 35 mm。院坪高程 24.573，压顶高 63 mm。')
def roof():
    skin=a.bvh([k for k,o in a.objects.items() if o['role']=='roof'])
    heights=[];miss=[]
    for x in np.linspace(-12.152,12.152,232):
        for y in np.linspace(-7.394,7.391,155):
            if abs(x)<6.369 and y<1.53537 or abs(x)<8.756 and y<-5.197:continue
            z=h(skin,world(x,y,31.42))
            if z is None:miss.append([x,y])
            else:heights.append(z)
    ridge=max(np.max(a.coords[k][:,2]) for k in a.objects if k.startswith('ridge.'))
    finial=max(np.max(a.coords[k][:,2]) for k in a.objects if k.startswith('scroll.'))
    return dict(hits=len(heights),min_z=min(heights),max_z=max(heights),miss_count=len(miss),
                misses=miss[:10],ridge_z=ridge,scroll_high_z=finial)
def approach():
    surface=a.bvh([k for k,o in a.objects.items() if o.get('walk_role') in ('both','support') and o['role']!='site'])
    full=[]
    for y in np.linspace(.185,1.971,9):
        record=[]
        for x in np.linspace(22.472,11.25,429):
            z1=h(surface,world(x,y,25.05),n=4)
            alt=ground(x,y)
            z=max(i for i in (z1,alt) if i is not None)
            record.append([x,z])
        jump=np.diff(np.array(record)[:,1])
        full.append(dict(y=y,max_up_m=max(jump),max_down_m=min(jump),start_z=record[0][1],end_z=record[-1][1]))
    stations=[];fsteps=[]
    route=next(p for p in M['paths'] if p['id']=='east_to_hall')
    for q in route['points']:
        x,y,z=local(q)
        alt=ground(x,y);z1=h(surface,world(x,y,z+.073),n=.235)
        support=max(i for i in (z1,alt) if i is not None)
        stations.append(abs(z-support))
    for y in np.linspace(.085,2.071,19):
        z0=ground(18.979,y)
        z1=h(a.specific('outdoor.step.1'),world(18.951,y,24))
        fsteps.append(z1-z0)
    return dict(lanes=full,stations_per_lane=429,entry_error=max(stations),entry_path_checks=len(stations),
                first_riser_range=[min(fsteps),max(fsteps)])
def run():
    global land
    report=info()
    bpy.ops.wm.open_mainfile(filepath=str(R/'model.blend'),load_ui=False);bpy.context.view_layer.update()
    a.objects={o['component_id']:o for o in bpy.data.collections['Campus_Model'].all_objects}
    a.coords={k:a.vertices(o) for k,o in a.objects.items()}
    data=np.load(R/'总图实面_R172.npz');assert a.digest(R/'总图实面_R172.npz')==mapdata['sha256']
    land=bv(data['tri'])
    report['map_triangles']=len(data['tri'])
    for k,fun in [('trusses',truss),('chairs',chairs),('perimeter',perimeter),('ground',grade),('roof',roof),('approach',approach)]:
        val=fun();report[k]=val
        print(k,str(val)[:1290],flush=True)
    tr=report['trusses'];gr=report['ground'];ac=report['approach']
    report['passed']=bool(report['perimeter']['missing_count']==0 and report['perimeter']['max_xy_offset_error_m']<.01
      and report['chairs']['max_gap_m']<.02 and not report['roof']['miss_count']
      and max(abs(v['gap']) for v in tr['seats'])<.002
      and not any(v['signed_gap'] is None or abs(v['signed_gap'])>.002 for v in tr['upper_to_purlin'])
      and tr['purlin_to_rafter_samples']==290 and max(map(abs,tr['purlin_to_rafter_signed_range_m']))<.002
      and not any(v['above_finished_floor'] or v['no_hit'] for v in gr['floors'].values())
      and max(t['max_up_m'] for t in ac['lanes'])<.231 and ac['entry_error']<.03)
    (R/'总图原位与节点复核.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,
           default=lambda v:v.item())+'\n',encoding='utf8')
    print('R17.2/338',report['passed'],flush=True)
    assert report['passed']
run()
