"""Read every actual floor plate, stair landing, lower wall and occupied anchor of the distribution."""
from pathlib import Path
import bpy,numpy as np,sys,time,gc,math
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from collections import Counter
from director17 import import_groups
from metrics17 import mem
SPACE=TEMP/'分栋查地';SPACE.mkdir(exist_ok=True,parents=True)
def one(code):
    body=LIBS/(code+'.blend')
    out=SPACE/(code+'.json');capture=out.with_suffix('.npz')
    info=read(VER/'实网格分库'/(code+'.json'))
    if out.is_file() and capture.exists() and read(out).get('input')==info['sha256'] and read(out)['result']==digest(capture):return
    assert digest(body)==info['sha256']
    idx=read(SHAPES/(code+'.json.gz'))
    bpy.ops.wm.read_factory_settings(use_empty=True);s=bpy.context.scene
    import_groups(s,body,['R17_Out_'+code,'R17_In_'+code])
    s.view_layers[0].update()
    cases=[];instances=[];surfaces=[];owners=[];activity=[];sets=[]
    for tag,entries in idx['parts'].items():
        for objid in sorted(set(v[2] for v in entries)):
            obj=s.objects[objid];m=obj.data;xyz=get_xyz(obj)
            selected=[r for r in entries if r[2]==objid]
            face_to=np.full(len(m.polygons),-1,dtype='i')
            for c,role,key,v,n,k,q,room in selected:
                a=xyz[v:v+n]
                if not len(a):continue
                kind=None
                if role in ('floor','floor_finish','sport_floor')or code=='000003'and '贯通楼板' in c:kind='slab'
                elif role in ('stair','step','staircase','landing','ramp')or code=='000003'and '楼梯' in c:kind='step'
                elif role in ('wall','ceiling','foundation','roof','column','load_bearing_wall'):
                    if role in ('ceiling','roof'):kind='cover'
                    elif role=='wall':kind='wall'
                    else:kind='bearing'
                elif role in ('door','door_frame','door_leaf','gate'):kind='door'
                lo=a.min(0);hi=a.max(0)
                if role in ('equipment','furniture','seat','fixture','exhibit')and (tag.startswith('R17_In')or room):
                    base=a[a[:,2]<lo[2]+.075]
                    if len(base):
                        mark=base.mean(0)
                        instances.append(np.r_[mark,lo,hi])
                        activity.append([c,room])
                if not kind:continue
                face_to[k:k+q]=len(cases)
                cases.append(dict(id=c,role=role,kind=kind,room=room,low=lo,high=hi,src=key,inside=tag.startswith('R17_In')))
            if np.max(face_to,initial=-1)<0:continue
            m.calc_loop_triangles()
            f_id=pull(m.loop_triangles,'polygon_index','i')
            hit=face_to[f_id]>=0
            j=face_to[f_id[hit]]
            tri=xyz[pull(m.loop_triangles,'vertices','i',3)[hit]]
            n=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            kind=np.array([dict(slab=0,step=1,cover=2,wall=3,bearing=4,door=5)[t['kind']] for t in cases],dtype='i')
            # Both upper and lower horizontal faces. Sloping steps and decks remain eligible.
            keep=(abs(n[:,2])>.00006)&(abs(n[:,2])>=.415*np.linalg.norm(n,axis=1))
            if not keep.any():continue
            surfaces.append(tri[keep].astype('f'));owners.append(j[keep].astype('i'))
    a=np.concatenate(surfaces);b=np.concatenate(owners)
    z=np.asarray(instances,'f').reshape(-1,9)
    np.savez_compressed(capture,tri=a,owner=b,anchors=z)
    write(out,dict(code=code,input=info['sha256'],result=digest(capture),parts=cases,fixtures=activity,
        faces=len(a),samples=len(z),roles=Counter(r['kind']for r in cases)))
    print(code,len(a),len(z),len(cases),round(capture.stat().st_size/1024),mem(),flush=True)
def land(source=SURF,outdir=SPACE,expected=None):
    if expected is None:expected=read(VER/'连续环境重开.json')['sha256']
    assert digest(source)==expected
    outdir.mkdir(exist_ok=True,parents=True)
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    s=bpy.context.scene;items=[]
    s.view_layers[0].update();dg=bpy.context.evaluated_depsgraph_get()
    for o in s.objects:
        if o.type!='MESH' or o.hide_render or not len(o.data.polygons):continue
        key=cid(o)
        if not key.startswith(('CAMPUS/TERRAIN/','CAMPUS/PAVE/','CAMPUS/R05/','CAMPUS/R06/','CAMPUS/R17/EXTRA/','R17/BANK/','R17/NORTH/JOIN/','R171/609/','R17/WEST/','R17/LINGNAN/','R171/162/SITE/','R171/000278/B1-BELOW-GRADE-EDGE','R171/RELIEF/','R171/000113/BASEMENT-APPROACH/','R171/WESTLAKE/NORTHEAST/')):continue
        if outdir!=SPACE and len(o.modifiers):o=o.evaluated_get(dg)
        m=o.data;m.calc_loop_triangles();xyz=get_xyz(o)
        tri=xyz[pull(m.loop_triangles,'vertices','i',3)]
        norm=np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]);j=norm[:,2]>.000002
        if not j.any():continue
        face=pull(m.loop_triangles,'polygon_index','i')[j];mat=pull(m.loop_triangles,'material_index','i')[j]
        a=m.attributes.get('source_surface_code')
        sc=pull(a.data,'value','i')[face]if a and a.domain=='FACE'else np.full(len(mat),-1,dtype='i')
        name='场地%03d'%len(items)
        dst=outdir/(name+'.npz')
        np.savez_compressed(dst,tri=tri[j].astype('f'),face=face,mat=mat,code=sc)
        items.append(dict(key=key,name=o.name,file=name,slots=[slot.material.name if slot.material else ''for slot in o.material_slots],
          minimum=tri[j].min((0,1)),maximum=tri[j].max((0,1)),sha=digest(dst),triangles=len(face)))
    write(outdir/'场地索引.json',dict(parent=digest(source),objects=items));print('tiles',len(items),flush=True)
def main():
    todo=sys.argv[sys.argv.index('--')+1:]
    if 'land'in todo:land()
    if 'all'in todo:
        plan=['000272','000004','000098','000102','000291','000091','000278','000282','000283','000289','000137']
        todo=plan+[p.stem for p in sorted(LIBS.glob('*.blend')) if p.stem not in plan]
    for key in todo:
        if key.isnumeric():one(key)
if __name__=='__main__':main()
