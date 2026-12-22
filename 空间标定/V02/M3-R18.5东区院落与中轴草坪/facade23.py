import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from base23 import *
from mathutils import Vector,Matrix
import bmesh,math
from finish18 import make,feed
from ground20 import mix,matnoise,maprange,scale
a=read(HALL/'model.json')['design_representation']['campus_basis_transform']
O=np.asarray(a['origin']);axes=np.array([a['x_hat'],a['y_hat']])
names={'slate':'6c5040','cream':'e5d9c1','ashlar':'baaa94','granite':'908677','buff':'c5b597','teak':'332321','sash':'532f23','pane':'364546','clay':'b26948','recess':'182f29','glazeshade':'245446','glaze':'378063','jade':'539179','brick':'a9593d','stone':'b8a78b','tawny':'bc7251','terracotta':'c57142','ochre':'d28c5b','sienna':'a7462a','mortar':'b8a48a','barge':'893f32','woodbuff':'997957','iron':'302a24','amber':'c9b28a','cobalt':'25466f'}
def finish(name,h):
 m=bpy.data.materials.new('R185 怀士堂 · '+name);m.use_nodes=True
 m.diffuse_color=colarr(h)
 g=m.node_tree;bs=g.nodes.get('Principled BSDF');pos=make(g,'NewGeometry',-1640,604).outputs['Position']
 shine=name in ('glaze','jade','glazeshade','pane','cobalt')
 timber=name in ('barge','woodbuff','teak','sash')
 soft=name in ('granite','ashlar','mortar','buff','brick','ochre','tawny','terracotta','clay','sienna')
 base=list(colarr(h));base[3]=1.
 large=matnoise(g,pos,2.43,-1180,704,'岁修与受潮')
 dots=matnoise(g,scale(g,pos,(1.,1.,.11) if timber else (1.0,1.,1.),-1478,-513),110. if not shine else 85.,-1130,-166)
 amp=maprange(g,large,.17,.77,.68,1.22,-871,558)
 m0=mix(g,1.,base,amp,-677,517,'MULTIPLY')
 grit=maprange(g,dots,.19,.8,.57 if soft else .82,1.28,-775,107)
 rgb=mix(g,.93,m0,grit,-436,461,'MULTIPLY')
 feed(g,bs.inputs[0],rgb)
 rough=maprange(g,large,.21,.71,.21 if shine else .53,.39 if shine else .87,-548,-131)
 feed(g,bs.inputs['Roughness'],rough)
 b=make(g,'Bump',-345,-474);b.inputs['Distance'].default_value=.0023 if soft else .00051;b.inputs['Strength'].default_value=.36
 feed(g,b.inputs['Height'],dots);feed(g,bs.inputs['Normal'],b.outputs[0])
 if name=='pane':
    bs.inputs['Transmission Weight'].default_value=.29;bs.inputs['IOR'].default_value=1.46
 if name=='iron':bs.inputs['Metallic'].default_value=.66
 if name=='amber':bs.inputs['Transmission Weight'].default_value=.21
 m['r185_basis']='HS-03,05 · inferred surface';return m
def adjust_mortar(s):
 chosen={}
 for o in s.objects:
    if not o.name.startswith('R17_Out_000129_'):continue
    for mat in o.data.materials:
        if not mat or mat.library or mat in chosen:continue
        name=mat.name
        if 'north-masonry'in name or '000129 brick'in name:amount=.44;tint='c97856'
        elif 'north-mortar'in name or '000129 joint'in name:amount=.74;tint='c3ac95'
        elif 'weathered-plinth-stone'in name:amount=.25;tint='b7ac91'
        else:continue
        g=mat.node_tree;ok=0
        for bs in list(g.nodes):
            if bs.type!='BSDF_PRINCIPLED' or not bs.outputs[0].is_linked:continue
            inp=bs.inputs[0];x,y=bs.location
            old=inp.links[0].from_socket if inp.is_linked else tuple(inp.default_value)
            c=mix(g,amount,old,colarr(tint),x-325,y+351)
            feed(g,inp,c);ok+=1
        if ok:chosen[mat]=ok;mat['r185_tint']=tint
 return {m.name:i for m,i in chosen.items()}
def insert(col,k,mats):
 r=read(WORK/(k+'.json.gz'))
 labels=sorted(set(r['mat']));ids={name:i for i,name in enumerate(labels)}
 m=bpy.data.meshes.new('R185 · 怀士堂'+k)
 m.from_pydata(r['v'],[],r['f']);m.update()
 for n in labels:m.materials.append(mats[n])
 m.polygons.foreach_set('material_index',np.array([ids[v]for v in r['mat']],'i'))
 if m.validate(verbose=False,clean_customdata=False):print('fixed mesh',k)
 o=bpy.data.objects.new({'tower-east':'怀士堂 · 东山花、陶格与檐托','tower-west':'怀士堂 · 西山花、陶格与檐托','portico':'怀士堂 · 三跨门廊、柱头与栏板'}[k],m)
 col.objects.link(o);tag(o,k)
 return o
def tag(o,key):
 o['component_id']='R185/129/'+key;o['part_id']='SYSU-SC-DRAFT-PART-000129';o['entity_id']='SYSU-SC-DRAFT-BLDG-000129';o['geometry_revision']='SYSU-SC-DRAFT-GEOM-000129-R001'
 o['evidence']='photo_estimated';o['sources']='HS-02 HS-03 HS-05 HS-06';o['r185_inferred']='profile and colours'
def lettering(col,mat,k,caption,at,sz):
 # Convert to mesh: only the glyph contours are retained and the floor line remains clear.
 font=bpy.data.curves.new('怀士堂铭文','FONT');font.body=caption;font.align_x='CENTER';font.align_y='CENTER';font.size=sz
 if k=='title':font.font=bpy.data.fonts.load('C:/Windows/Fonts/simsun.ttc',check_existing=True)
 font.resolution_u=4;font.extrude=.0024
 o=bpy.data.objects.new('R185 · '+caption[:6],font)
 col.objects.link(o)
 x,y,z=at;u,v=axes
 o.matrix_world=Matrix([[-u[0],0,v[0],O[0]+x*u[0]+y*v[0]],[-u[1],0,v[1],O[1]+x*u[1]+y*v[1]],[0,1,0,z],[0,0,0,1]])
 bpy.context.view_layer.update()
 me=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
 new=bpy.data.objects.new('铭牌 · '+k,me);new.matrix_world=o.matrix_world.copy();me.materials.append(mat);col.objects.link(new);tag(new,'plaque/'+k)
 col.objects.unlink(o)
def main():
 s=op(was(HUA));col=bpy.data.collections['R17_Out_000129']
 maps=read(WORK/'hallmap.json')
 removed=['portico-columns','portico-balustrades','historic-downpipes']+['north-tower-'+side+'-relief'for side in 'we']+['north-tower-'+side+'-openings'for side in 'we']+['north-low-'+side+'-sashes'for side in 'we']
 roof=['roof-tower-west','tiles-tower-west','roof-tower-east','tiles-tower-east']
 changes=[]
 for i in range(3):
    name='R17_Out_000129_%03d'%i;o=bpy.data.objects[name];me=o.data
    v=xyz(o).astype(float);old=np.load(WORK/('hallold-'+name+'.npz'))
    assert np.max(abs(old['v']-v))<.00001 and np.max(abs(np.array(o.matrix_world)-np.eye(4)))<.000001
    dead=np.zeros(len(v),bool)
    for k in removed:
        j,a,b=maps[k]
        if j==i:dead[a:b]=True
    for k in roof:
        j,a,b=maps[k]
        if i!=j:continue
        x=7.15 if 'east'in k else -7.15
        local=(v[a:b,:2]-O)@axes.T
        local[:,0]=x+(local[:,0]-x)*4.145/3.38
        local[:,1]=-.5+((local[:,1]+.5)*1.064)+.357
        v[a:b,:2]=local@axes+O
    me.vertices.foreach_set('co',v.astype('f').ravel());me.update()
    before=len(me.polygons)
    bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table()
    discard=[bm.verts[j]for j in np.flatnonzero(dead)]
    assert all(all(dead[p.index]for p in f.verts)for q in discard for f in q.link_faces)
    bmesh.ops.delete(bm,geom=discard,context='VERTS')
    bm.to_mesh(me);me.update();bm.free()
    changes.append([name,before,len(me.polygons),int(dead.sum())])
 tint=adjust_mortar(s)
 mats={n:finish(n,h)for n,h in names.items()}
 bodies=[insert(col,k,mats)for k in ['tower-east','tower-west','portico']]
 lettering(col,mats['cream'],'number','492',(1.437,-1.987,20.665),.167)
 # Left-hand plaque as seen from the north is untranscribed. The right-hand board bears the building name.
 lettering(col,mats['iron'],'title','懷\n士\n堂',(-2.98,-2.055,22.34),.281)
 s.view_layers[0].update()
 print('shell',len(col.objects),[len(o.data.polygons)for o in bodies],flush=True)
 save23(HUA)
 write(QA/'492北立面.json',dict(original=digest(was(HUA)),result=digest(HUA),removals=removed,changed_roof=roof,matched=changes,old_half_width=3.38,new_half_width=4.145,tint=tint,edit=[{'id':cid(o),'count':len(o.data.polygons)}for o in bodies],status='photo_estimated'))
if __name__=='__main__':main()
