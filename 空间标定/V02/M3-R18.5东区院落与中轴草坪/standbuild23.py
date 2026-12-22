import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
import json
path=DELIVERY/'装配/英东运动场.blend'
def assemble():
 s=op(was(path))
 old=HOME.parent/'M4-南校园三分钟宣传片/表演/英东/工作/assets'
 report=read(QA/'分段看台重建.json')
 models={}
 for rec in report['segments']:
    label=rec['id'];o=bpy.data.objects['YD.'+label]
    d=np.load(old/(label+'.npz'))
    print(label,len(o.data.vertices),len(d['co']),[m.name for m in o.data.materials],flush=True)
    assert len(o.data.vertices)==len(d['co'])
    assert np.max(abs(xyz(o)-d['co']))<.0002
    assert len(o.data.materials)==len(d['palette'])
    for i,m in enumerate(o.data.materials):models[d['palette'][i]]=m
 for rec in report['segments']:
    label=rec['id'];o=bpy.data.objects['YD.'+label];d=np.load(WORK/'seats'/(label+'.npz'));prior=o.data
    co=d['co'];ix=d['ix'];stop=d['stop'];count=len(stop)
    me=bpy.data.meshes.new(label+' · 连续座排')
    transform=np.array(o.matrix_world.inverted())
    origin=co@transform[:3,:3].T+transform[:3,3]
    me.vertices.add(len(co));me.vertices.foreach_set('co',origin.astype('f').ravel())
    me.loops.add(len(ix));me.loops.foreach_set('vertex_index',ix.astype('i'))
    me.polygons.add(count);me.polygons.foreach_set('loop_start',np.r_[0,stop[:-1]].astype('i'))
    for code in d['palette']:me.materials.append(models[code])
    me.polygons.foreach_set('material_index',d['colors'].astype('i'))
    me.polygons.foreach_set('use_smooth',d['smooth'].astype('?'));me.update(calc_edges=True)
    o.data=me;o['r185_seat_sections']=1;o['r185_dedicated_gates']=label!='Arc.12'
    for key in ('sections','yd_sections'):
        if key in o:o[key]=1
 save23(path)
 s=op(path)
 for rec in report['segments']:
    o=bpy.data.objects['YD.'+rec['id']]
    assert len(o.data.vertices)==rec['v_after'] and len(o.data.polygons)==rec['n_faces']
    expect=np.load(WORK/'seats'/(rec['id']+'.npz'))['co']
    error=np.max(np.abs(xyz(o)-expect))
    print(rec['id'],error)
    assert error<.00015
 print('12 sections checked')
if __name__=='__main__':assemble()
