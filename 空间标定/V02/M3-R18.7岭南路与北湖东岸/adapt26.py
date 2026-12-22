import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from edition26base import *
from inject26 import material,store
from finish18 import make,feed
from ground20 import mix
def sitework():
 dest=EXTG/'新增入图库/SCX000286.blend'
 s=op(dest);g=bpy.data.collections['R188_Court']
 name='R188 · 十友堂北庭'
 assert name not in bpy.data.collections
 garden=bpy.data.collections.new(name);g.children.link(garden)
 pal=dict(mortar='795448',stone='b2a994',light='cebdab',slate='867668',clay='a55535',earth='8e4326',rose='b9664a',wood='6a4b37',bark='795344',leaf='416027',shade='2b4927',bud='88a141',spine='676634',stem='516035',pink='d696c3',spring='638432',petal='b568ae')
 mats={k:material('537 '+k,h)for k,h in pal.items()}
 for k in ['leaf','shade','bud','spring','petal','pink']:
    m=mats[k];g0=m.node_tree;bs=g0.nodes.get('Principled BSDF')
    bs.inputs['Specular IOR Level'].default_value=.22;out=g0.nodes.get('Material Output')
    t=make(g0,'BsdfTranslucent',125,-331);feed(g0,t.inputs[0],bs.inputs[0].links[0].from_socket)
    a=make(g0,'MixShader',470,41);a.inputs[0].default_value=.22;feed(g0,a.inputs[1],bs.outputs[0]);feed(g0,a.inputs[2],t.outputs[0]);feed(g0,out.inputs[0],a.outputs[0])
 rec={}
 for k,row in read(DATA/'537庭地.json.gz').items():
    q=bpy.data.meshes.new('537 北庭 '+k);q.from_pydata(row['v'],[],row['f']);q.update()
    keys=sorted(set(row['mi']))
    for n in keys:q.materials.append(mats[n])
    q.polygons.foreach_set('material_index',np.asarray([keys.index(m)for m in row['mi']],'i'))
    q.polygons.foreach_set('use_smooth',np.array(row['smooth'],'?'));q.validate();q.update()
    o=bpy.data.objects.new(q.name,q);garden.objects.link(o)
    o['component_id']='R188/537/'+k;o['part_id']='SYSU-SC-DRAFT-PART-000014';o['entity_id']='SYSU-SC-DRAFT-BLDG-000014';o['geometry_revision']='SYSU-SC-DRAFT-GEOM-000014-R001'
    o['evidence_state']='photo_estimated';o['source_ids_json']='["NORTH"]';rec[cid(o)]=len(q.polygons)
 write(CHECK/'北庭装配.json',rec)
 tmp=dest.with_name('临时场地R188.blend')
 store(tmp);assert dest.stat().st_nlink==1;os.replace(tmp,dest)
def correct():
 p=Path('新增入图库/SCX000014.blend')
 s=op(OUT/'装配'/p)
 # The lighter clay in the current north photograph retains the per-brick hue variation calculated by 537.
 refs=[]
 for m in bpy.data.materials:
    k=m.name.split()[-1]
    if k not in ('clay','fired','mortar','soldier')or '537'not in m.name:continue
    g=m.node_tree;bs=next((b for b in g.nodes if b.type=='BSDF_PRINCIPLED'),None)
    if bs is None:continue
    fac={'clay':(1.09,1.39,1.27,1),'fired':(1.14,1.32,1.22,1),'mortar':(1.06,1.11,1.05,1),'soldier':(1.05,1.24,1.11,1)}[k]
    inp=bs.inputs[0];x,y=bs.location;src=inp.links[0].from_socket if inp.is_linked else inp.default_value[:]
    prev=list(m.diffuse_color);m.diffuse_color=[a*b for a,b in zip(prev,fac)]
    feed(g,inp,mix(g,1.,src,fac,x-271,y+295,'MULTIPLY'))
    m['r188_source']='NORTH, photo estimate';refs.append([k,prev,list(m.diffuse_color)])
 write(CHECK/'砖色评估.json',refs)
 print('colors',len(refs),flush=True);assert len(refs)>=3
 store(EXTG/p)
if __name__=='__main__':correct();sitework()
