"""Non-destructive ground contact after grade changes. Basis vertices and prior masks stay immutable."""
from pathlib import Path
import bpy,sys,math,numpy as np
from mathutils import Vector
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from north_io17 import get_xyz
from ground17 import pull
import hard_shoulder171 as masks
import continuous171 as cont
from survey_candidates import cast
from seat17 import grid_for,ground
import north_landmarks_r17
NAME='R17.1 · 北湖八树接回有效土面'
COHORT=VER/'北湖老树接回实面记录.json'
LAYER=VER/'旧地被退让和悬空修订.json.gz'
NORTH='CAMPUS/TERRAIN/0/1/0/R17-LAKE'
def plan(s):
    report=read(masks.REF);ground_set=read(VER/'旧树与承托近场分辨.json')['links']
    signals={item['k']:item for item in ground_set if item['role']=='tree_point_instances' and .03<item['prior_delta']<1.40 and item['visible'][0][0]==NORTH}
    assert len(signals)==8
    terrain=next(o for o in s.objects if cid(o)==NORTH)
    inv=terrain.matrix_world.inverted()
    def spot(x,y):
        ok,p,n,index=terrain.ray_cast(inv@Vector((x,y,12.12)),Vector((0,0,-1.)),distance=6.12)
        assert ok,(x,y)
        return float((terrain.matrix_world@p).z)
    requests=defaultdict(dict);sketch=[]
    for key,row in signals.items():
        x,y,z=row['pt'];obj=s.objects[row['host']];idx=row['i']
        assert np.linalg.norm(get_xyz(obj)[idx]-[x,y,z])<.0002
        assert not masks.preexisting(obj)[idx]
        after=spot(x,y)
        requests[row['host']][idx]=float(after)
        sketch.append(dict(tree=key,host=row['host'],index=idx,old=[x,y,z],new=[x,y,after],before=z-after))
    spurs=[]
    for ob in s.objects:
        if ob.type!='MESH'or ob.hide_render or not ob.get('r17_root_support_controls'):continue
        ctl=json.loads(ob['r17_root_support_controls'])
        start=0;points=None
        for root in ctl:
            last=root['tip_ring_start']+root['tip_ring_vertices']
            if root['tree'] in signals:
                n=root['tip_ring_vertices'];assert (last-start)%n==0 and n>=4
                if points is None:points=get_xyz(ob)
                row=[]
                for j in range(start,last,n):
                    station=points[j:j+n];x,y=station.mean(0)[:2];level=spot(x,y)
                    heights=np.array([spot(a,b) for a,b,_ in station])
                    depth=np.percentile(station[:,2],13)
                    amount=station[:,2]-depth
                    for k,v in enumerate(amount):
                        # Lower flanks and the centre of the root actually enter the retied soil.
                        z=.82*heights[k]+level*.18+v-.009
                        if station[k,2]<depth+.002:z=min(z,heights[k]-.004)
                        requests[ob.name][j+k]=z
                    row.append([j,x,y,level,float(np.min(station[:,2])),float(np.max(amount))])
                spurs.append([ob.name,root['tree'],start,last,n,row])
            start=last
    records=[]
    for name,vals in requests.items():
        obj=s.objects[name];p=get_xyz(obj)
        assert obj.data.shape_keys is None and obj.data.users==1
        records.append(dict(host=name,source_sha256=masks.signature(obj),offsets=[[int(i),float(p[i,2]),float(z)]for i,z in sorted(vals.items())]))
    write(COHORT,dict(mode='相对形态键修正，XY 坐标和所有基准点保留，树高保持。伏根逐断面换承托。',ground=NORTH,trees=sketch,spurs=spurs,hosts=records))
    roll=report['off']
    for name,kind,rec in report['needs_review']:
        j,pt,reason,delta,tag,m=rec
        if kind=='ground_point_instances' and delta>.03 and -463<pt[0]<-437 and -412<pt[1]<-395:
            obj=s.objects[name]
            data=roll.setdefault(name,dict(source_signature=masks.signature(obj),count=len(obj.data.vertices),rows=[]))
            data['rows'].append([j,pt,'lower_bay_from_609',delta,tag,m])
    counts=Counter(q[2] for d in roll.values()for q in d['rows'])
    for entry in roll.values():
        entry['rows'].sort(key=lambda x:x[0]);assert len(set(r[0]for r in entry['rows']))==len(entry['rows'])
    report.update(off=roll,changes=counts,description='按保存实面停显原低层锚点，包含园西湖换岸后浮起的旧地被。岸边乔木逐株另查。')
    write(LAYER,report)
    print('resnap planned',len(signals),len(spurs),len(records),counts,flush=True)
def correct(s):
    data=read(COHORT)
    for row in data['hosts']:
        o=s.objects[row['host']]
        assert masks.signature(o)==row['source_sha256']
        if o.data.shape_keys and o.data.shape_keys.key_blocks.get(NAME):continue
        assert not o.data.shape_keys
        o.shape_key_add(name='原登记点与旧试显',from_mix=False)
        variant=o.shape_key_add(name=NAME,from_mix=False)
        inv=o.matrix_world.inverted()
        xyz=get_xyz(o)
        for j,prior,z in row['offsets']:
            assert abs(xyz[j,2]-prior)<.0002
            variant.data[j].co=inv@Vector((*xyz[j,:2],z))
        variant.value=1.;o.data.update()
        o['r171_ground_reread']=digest(COHORT)
    s.view_layers[0].update()
def apply(s):
    plan(s);correct(s)
    masks.REF=LAYER
    result=masks.apply(s)
    assert result['passed']
    return review(s)
def review(s):
    masks.REF=LAYER
    omissions=masks.review(s)
    scene=read(COHORT);t=next(o for o in s.objects if cid(o)==NORTH)
    inv=t.matrix_world.inverted()
    fails=[];largest=0.;old=0.;positions={};roots=[]
    for row in scene['hosts']:
        o=s.objects[row['host']]
        raw=masks.signature(o)
        if raw!=row['source_sha256'] or o.data.shape_keys is None:fails.append(o.name);continue
        key=o.data.shape_keys.key_blocks[NAME]
        if abs(key.value-1.)>.00001 or key.mute:fails.append([o.name,'inactive key'])
        p=pull(key.data,'co','f',3).astype('d')
        pos=p@np.array(o.matrix_world.to_3x3()).T+np.array(o.matrix_world.translation)
        positions[o.name]=pos
        for j,was,should in row['offsets']:
            largest=max(largest,abs(pos[j,2]-should));old=max(old,abs(should-was))
    targets={};codes=[]
    for rec in scene['trees']:
        host=s.objects[rec['host']];q=positions[host.name][rec['index']]
        if masks.preexisting(host)[rec['index']]:fails.append([rec['tree'],'former omission conflicts'])
        targets.setdefault(host.name,[]).append((rec['tree'],q))
    dg=bpy.context.evaluated_depsgraph_get()
    pts=defaultdict(list)
    for inst in dg.object_instances:
        if inst.is_instance and inst.parent is not None and inst.parent.original.name in targets:
            v=inst.matrix_world.translation
            if 120.<v.x<165. and 430.<v.y<460.:pts[inst.parent.original.name].append(tuple(v))
    for host,array in targets.items():
        for key,q in array:
            candidates=pts[host]
            miss=float(np.linalg.norm(np.asarray(candidates)-q,axis=1).min()) if candidates else None
            ok,location,nn,id_=t.ray_cast(inv@Vector([q[0],q[1],12.12]),Vector((0,0,-1)),distance=6.12)
            gap=q[2]-(t.matrix_world@location).z if ok else 1.
            if abs(gap)>.00012 or miss is None or miss>.003:fails.append([key,miss,gap])
            codes.append(dict(tree=key,physical_hit=ok,final_gap_m=gap,instance_to_grade=miss))
    support=[]
    for host,tree,low,high,n,bands in scene['spurs']:
        v=positions[host][low:high].reshape(-1,n,3)
        for i,r in enumerate(v):
            delta=[]
            for x,y,z in r:
                found,hit,_,_=t.ray_cast(inv@Vector((x,y,12.12)),Vector((0,0,-1)),distance=6.12)
                if found:delta.append(z-(t.matrix_world@hit).z)
            if not delta or min(delta)>.0001:fails.append((tree,'unseated root ring',i))
            else:support.append(min(delta))
    return dict(passed=not fails and omissions['passed']and largest<.00025,off=omissions,tree_instances=codes,
      root_bundles=len(scene['spurs']),section_stations=len(support),largest_offset_m=old,position_error=largest,errors=fails[:11])
def main():
    bpy.ops.wm.open_mainfile(filepath=str(cont.BASE),load_ui=False,use_scripts=False)
    s=bpy.context.scene;s.view_layers[0].update()
    r=apply(s);print('result',str(r['errors'])[:480],r['position_error'],r['off'],flush=True)
    write(VER/'北湖新根高回读.json',r)
    assert r['passed']
if __name__=='__main__':main()
