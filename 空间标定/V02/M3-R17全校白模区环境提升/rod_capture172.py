"""Read candidate linear parts from signed .blend files. Keep original part, component,
vertex and polygon ranges. Every branch must be traceable back to the editable source."""
from pathlib import Path
import bpy,numpy as np,gc,sys,re,math,hashlib,json,time
from collections import Counter,defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parent))
from library172 import *
from intake172 import PLANIN
from north_io17 import get_xyz
OUTDIR=TEMP/'线性构件接点'
OUTDIR.mkdir(exist_ok=True,parents=True)
ROLES={'handrail','rail','railing','guardrail','staircase_railing','hand_rail','balustrade','balcony','ramp_rail'}
MICRO=r'(?i)(microphon|(?<![a-z])mic(?![a-z])|gooseneck|话筒|麦克风|会议麦|声讯)'
MORE=r'(?i)([._ /\-](?:rail|guard|banister|handrail|bannister|hand_rail|balustrade|railing)(?:$|[._ \-])|扶手|栏杆|护栏|栏板)'
def classify(uid,role,proposed):
    if re.search(MICRO,uid):return 'audio'
    if role in ROLES or re.search(MORE,uid):return 'rail'
    if proposed and role in ('equipment','light','luminaire','stair','lamp','fixture','desk','table','seat','window'):return 'equipment'
    return ''
def collect(key,src,ids,new):
    dst=OUTDIR/key
    dst.mkdir(parents=True,exist_ok=True)
    stamp=digest(src);where=dst/'manifest.json'
    if where.exists()and read(where).get('hash')==stamp and (dst/'mesh.npz').is_file():
        if not any(row['category']=='audio'and not re.search(MICRO,row['component'])for row in read(where)['items']):return
        print('correct audio tag',key,flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    objkeys=sorted(ids)if not new else None
    with bpy.data.libraries.load(str(src),link=True)as(a,d):
        if new:d.collections=['R172_In_'+key,'R172_Out_'+key]
        else:
            assert set(objkeys)<=set(a.objects)
            d.objects=objkeys
    loc=defaultdict(list)
    if new:
        obs=list(dict.fromkeys(x for g in d.collections for x in g.all_objects if x.type=='MESH'))
        for o in obs:
            role=o.get('role','');id=cid(o)
            note=classify(id,role,True)
            if note:loc[o].append((id,role,o.name,0,len(o.data.vertices),0,len(o.data.polygons),o.get('room_id',''),note))
    else:
        for o in d.objects:loc[o]=ids[o.name]
    p=bpy.context.scene
    for o in loc:p.collection.objects.link(o)
    p.view_layers[0].update()
    rows=[];vlist=[];loops=[];counts=[];material=[];areas=[];index=0;faces=0;corners=0
    ptrs=[]
    for o,commands in loc.items():
        m=o.data;xyz=get_xyz(o);bounds=pull(m.polygons,'loop_start','i')
        n=pull(m.polygons,'loop_total','i');f=pull(m.loops,'vertex_index','i')
        slots=pull(m.polygons,'material_index','i')
        materialnames=[q.material.name if q.material else ''for q in o.material_slots]
        group=len(ptrs)
        ptrs.append(dict(name=o.name,matrix=np.asarray(o.matrix_world),q=len(o.data.vertices),total=len(o.data.polygons),
             slots=materialnames,has_uv=len(m.uv_layers),modifier_count=len(o.modifiers),signed_source=o.library.filepath if o.library else ''))
        for uid,role,obj,start,amount,fi,fi_n,room,source in commands:
            if amount<12 or fi_n<4:continue
            cat=xyz[start:start+amount];nc=n[fi:fi+fi_n]
            c=int(bounds[fi]);length=int(nc.sum());loops0=f[c:c+length]-start
            assert loops0.min()>=0 and loops0.max()<amount,(uid,loops0.min(),loops0.max(),amount)
            vlist.append(cat.astype('d'));counts.append(nc);loops.append(loops0+index);material.append(slots[fi:fi+fi_n])
            rows.append(dict(component=uid,role=role,room=room,object_index=group,category=source,nvert=amount,nfaces=fi_n,
                old_start=start,old_fi=fi,vertex=index,face=faces,corner=corners,corner_count=length))
            index+=amount;faces+=fi_n;corners+=length
    if not vlist:
        if where.exists():write(where,dict(code=key,items=[],empty=True,hash=stamp))
        return
    save=dst/'mesh.npz'
    np.savez_compressed(save,xyz=np.concatenate(vlist),count=np.concatenate(counts),corners=np.concatenate(loops),mat=np.concatenate(material))
    write(where,dict(code=key,hash=stamp,source=src.relative_to(REV).as_posix(),data=digest(save),receiving=new,objects=ptrs,items=rows,nverts=index,nfaces=faces))
    print('read',key,len(rows),index,faces,dict(Counter(r['category']for r in rows)),flush=True)
def run():
    keys=sys.argv[sys.argv.index('--')+1:];total=0
    if 'native' in keys:
        for k,rec in read(PLANIN)['placements'].items():collect(k,PILOT/(k+'.blend'),None,True)
    if 'packed' in keys:
        for path in sorted(SHAPES.glob('0*.json.gz')):
            code=path.name[:6];index=read(path);used=defaultdict(list)
            for group,rows in index['parts'].items():
                for row in rows:
                    cid0,role,ob=row[:3]
                    mode=classify(cid0,role,False)
                    if mode:used[ob].append(row+[mode]);total+=1
            if used:collect(code,LIBS/(code+'.blend'),used,False)
    print('indexed',total,flush=True)
if __name__=='__main__':run()
