"""Extract the lower outdoor hard faces from the actual, signed 98 building libraries. No edit of the input."""
import sys,bpy,numpy as np,gc,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from phase171 import *
from ground17 import pull
from north_io17 import get_xyz
from director17 import import_groups
FIELD=TEMP/'硬铺真实表面'
FIELD.mkdir(exist_ok=True)
ROLES={'step','stair','foundation_step','ramp','steps','stairs','stair_landing','stair_structure','site','landing','entry_threshold',
       'foundation','retaining_wall','site_detail','platform','apron','door_sill','patio','paving','pavement','column','pier','plinth',
       'water','site_path','walkway','threshold','balcony','walkway_deck','floor','access','porch','paving_tile','curb','floor_finish'}
SCORES=re.compile('plaza|garden.wall|stair|tread|threshold|patio|site[._/-]|entry[-_.]?plinth|landing|porch|doorstep|hardscap|parvis|pavement|sidewalk|approach|forecourt|apron|ramp|paving|地坪|廊台|台阶|前庭|门槛|平台|踏步|梯段|楼梯|贯通楼板|前廊|外廊',re.I)
REJECT=re.compile('canopy|shade|roof|gutter|drip|rail(ing)?|glaz|lamp|upper-level|glass|stencil|truss|pool_water|window|handhold|poster|ventilation|wall.?mounted|井盖文字|栏杆|木窗|檐|墙饰|吊顶|线脚',re.I)
def acquire(code):
    fn=LIBS/(code+'.blend')
    h=read(VER/'实网格分库'/(code+'.json'))['sha256']
    cache=FIELD/(code+'.npz');record=FIELD/(code+'.json')
    if record.exists()and cache.is_file()and read(record)['source_sha']==h and read(record)['summary']==digest(cache):return
    assert digest(fn)==h
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene;g='R17_Out_'+code
    import_groups(s,fn,[g]);s.view_layers[0].update()
    layout=read(SHAPES/(code+'.json.gz'))['parts'][g]
    ids=[];tr=[];material=[];lookup=[]
    for name in sorted(set(q[2]for q in layout)):
        o=s.objects[name]
        if o.hide_render:continue
        m=o.data;comp=np.full(len(m.polygons),-1,'i')
        for key,role,mesh,v,n,first,last,seat in layout:
            if mesh!=name or REJECT.search(key):continue
            if role not in ROLES and not SCORES.search(key):continue
            comp[first:first+last]=len(lookup)
            lookup.append(dict(id=key,role=role,name=name))
        if not np.any(comp>=0):continue
        m.calc_loop_triangles();face=pull(m.loop_triangles,'polygon_index','i')
        sel=comp[face]>=0
        p=get_xyz(o)[pull(m.loop_triangles,'vertices','i',3)[sel]]
        nrm=np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])
        # Consider both windings. Several inherited ground plates were drawn with reversed top faces.
        valid=(abs(nrm[:,2])>.0003)&(np.abs(nrm[:,2])>.70*np.linalg.norm(nrm,axis=1))
        if not valid.any():continue
        retained=face[sel][valid];tr.append(p[valid].astype('f'));ids.append(comp[retained])
        names=[a.material.name if a.material else ''for a in o.material_slots]or ['']
        material.extend(np.array(names)[pull(m.polygons,'material_index','i')[retained]].tolist())
    keys,values=np.unique(np.array(material),return_inverse=True)
    assert tr,code
    np.savez_compressed(cache,tri=np.concatenate(tr),id=np.concatenate(ids),mat=values.astype('i'))
    write(record,dict(source_sha=h,summary=digest(cache),slots=keys.tolist(),parts=lookup,triangles=len(material),code=code))
    print('bays',code,len(material),flush=True)
if __name__=='__main__':
    seq=sys.argv[sys.argv.index('--')+1:]
    if 'all'in seq:seq=['000091','000139','000129','000291']+[m.stem for m in sorted(LIBS.glob('??????.blend'))]
    for b in dict.fromkeys(seq):acquire(b)
