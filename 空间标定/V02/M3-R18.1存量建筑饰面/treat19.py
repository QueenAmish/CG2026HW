import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from pbr19 import *
from classify19 import *
from assets18 import geometry
from shader_walk171 import leaves
import bpy
def accents(c,scene,survey):
 sample=DATA/'segments'/(c+'.json.gz')
 result=[]
 if not sample.exists():return result
 q=read(sample);cache={};values={}
 for a,role,ob,start,n,_,centre in q:
    o=scene.objects.get(ob)
    if not o or o.type!='MESH':continue
    if ob not in cache:
        m=o.data
        idx=np.empty(len(m.polygons),'i');m.polygons.foreach_get('material_index',idx)
        cache[ob]=(m,idx,[survey['materials'].get(slot.material.name,{}).get('src',slot.material.name).lower().split(' ')[-1].strip('/') if slot.material else ''for slot in o.material_slots])
    m,idx,slot=cache[ob];s=a.lower()
    for j in np.unique(idx[start:start+n]):
        if j>=len(slot):continue
        t=slot[j];hex=None
        if role=='roof'and (t in ['floor','paving','concrete','structure','slab','tile','soffit','precast','deck','porcelain']) and not any(w in s for w in ['drain','vent','pole','antenna','soffit','parapet','edge','equipment','bracket','flashing']):
            hex=PROFILES[c]['roof']
        if ('rf-structural-slab'in s or 'rf-continuous-concrete'in s or 'roof-deck'in s or 'roof_deck'in s)and t in ('paving','floor','precast','slab','concrete'):hex=PROFILES[c]['roof']
        if c=='000296':
            if 'inscribedchinese'in s:hex='c99747'
            elif 'lowroundvolumecap'in s and t=='roof':hex='626963'
            elif 'northfacingcourse' in s or 'northcoping' in s:hex='a09b92'
            elif ('annex' in s or 'roundhall'in s) and t in ('lime','concrete'):hex='c8bcaa'
            elif 'east' in s and ('inscribed'in s or 'signwall'in s) and t=='wall':hex='a86050'
            elif 'bracket' in s:hex='b8ac96'
        if c=='000220':
            if 'upper_square' in s and t=='roof':hex='9f5633'
            if s.startswith('tower')and t=='wall':hex='d1ad75'
            if 'moulding_and_clock'in s and t=='metal':hex='a77b42'
            if 'east.white' in s and t in ('wall','trim'):hex='dccfb4'
            if 'triple_arch'in s and t=='wall':hex='cea769'
            if s.startswith('shell.') and t=='trim'and 'window' in s:hex='955c42'
            if 'drainage' in s and t=='wall':hex='b39365'
        if c=='000284':
            if 'shallow_slope'in s and t=='roof':hex='a7a7a0'
            if 'service_enclosures'in s:hex='958e83'if t=='stone'else'cbc4b1'
            if 'arch'in s and t=='brick':hex='934735'
        if c=='000135':
            if 'main_shallow'in s and t=='roof':hex='787b7b'
            if 'technical_high'in s and t=='roof':hex='949184'
            if 'enamel_board'in s:hex='194f5f'
            if 'portico' in s and t in ('canopy','trim','fine'):hex='ded1b7'
        if c=='000113':
            if '-e-screen'in s and t=='screen':hex='2d393f'
            if '-s-'in s and t in ('wall','spandrel','louver','panel','tile'):hex='925544'
            if 'lattice'in s and t=='concrete':hex='c8c8bc'
            if 's-window-trays'in s and t=='metal':hex='8e513d'
            if 'east'in s and t=='stone':hex='526068'
        if c=='000102':
            if 'bands'in s and t=='tile':hex='aa8572'
            if 'crown'in s and t=='trim':hex='555e61'
        if c=='000295':
            if 'tower' in s and 'cone'in s and t not in ('glass','clear'):hex='41665b'
            if 'signband'in s:hex='9f3425' if 'letter'in t else 'd9d2bd'
            if 'entry-column'in s and t=='column':hex='bc644f'
            if ('belt'in s or 'red' in s) and t in ('joint','coping','band'):hex='9f4435'
        if c=='000273':
            if ('door'in s or 'entry'in s)and t in ('frame','trim','metal'):hex='863e32'
            if 'collector'in s and t not in ('metal','frame'):hex='425961'
        if c in ('000282','000283'):
            if 'facade'in s and t in ('cladding','brick','masonry'):hex='b4563d' if c=='000282' else 'a94e38'
            if ('headhouse'in s or 'parapet'in s) and t in ('trim','stone','concrete'):hex='c4b6a1'
            if 'sill'in s and t=='stone':hex='ded3bc'
        if c=='000291':
            if 'planted' in s:hex='637647'
            if 'roof' in s and t=='precast':hex='868a82'
        if c=='000140'and t=='wall'and 'panel'in s:hex='d2c9b4'
        if c=='000065' or c=='000066' or c=='000015' or c=='000019':
            if 'roof' in s and t in ('structure','plaster'):hex='b4ad99'
            if 'balcony'in s and t in ('structure','pilaster'):hex='d8cfb9'
        if not hex:continue
        ids=start+np.flatnonzero(idx[start:start+n]==j)
        if not len(ids):continue
        if ob not in values:values[ob]=np.zeros((len(m.polygons),4),'f')
        values[ob][ids]=colarr(hex)
        result.append([a,ob,t,hex,len(ids)])
 for ob,color in values.items():
    m=cache[ob][0]
    att=m.attributes.new('r181_local_coat','FLOAT_COLOR','FACE')
    att.data.foreach_set('color',color.ravel())
 return result
def toproof(scene,k):
 if k not in ('000127','000270'):return set()
 target='103 soffit' if k=='000127' else 'R17 000270 lining a909af190ac'
 updated=set();areas=[];dg=bpy.context.evaluated_depsgraph_get()
 for o in scene.objects:
    if o.type!='MESH' or not o.name.startswith('R17_Out_'):continue
    indices=[i for i,z in enumerate(o.material_slots)if z.material and z.material.name==target]
    if not indices:continue
    m=o.data;n=len(m.polygons)
    mat=np.empty(n,'i');norm=np.empty((n,3),'f');pos=np.empty((n,3),'f')
    m.polygons.foreach_get('material_index',mat);m.polygons.foreach_get('normal',norm.ravel());m.polygons.foreach_get('center',pos.ravel())
    nz=(norm@np.asarray(o.matrix_world)[:3,:3].T)[:,2];v=np.zeros(n,'f')
    for j in np.where(np.isin(mat,indices)&(nz>.54))[0]:
        p=(np.asarray(o.matrix_world)[:3,:3]@pos[j]+np.array(o.matrix_world)[:3,3])
        ok,xyz,nrm,i,first,_=scene.ray_cast(dg,(float(p[0]),float(p[1]),115.),(0.,0.,-1.),distance=145)
        if ok and first==o and abs(xyz.z-p[2])<.006:v[j]=1.
    # Include complete registered roof faces. A centroid under a penthouse does not turn the exposed part into a ceiling.
    if k=='000270':
        for ident,role,owner,st,nv,first,num,room in read(SHAPES/(k+'.json.gz'))['parts']['R17_Out_'+k]:
            if owner==o.name and ident in ('ROOF-A2','ROOF-A6'):
                seg=slice(first,first+num)
                v[seg]=np.maximum(v[seg],(np.isin(mat[seg],indices)&(nz[seg]>.54)).astype('f'))
    if v.any():
        att=m.attributes.new('r181_exterior_top','FLOAT','FACE');att.data.foreach_set('value',v)
        areas.append((o.name,int(v.sum()),round(sum(p.area for p in m.polygons if v[p.index]),2)))
        updated.add(target)
 assert updated,(k,target)
 write(DATA/('deck'+k+'.json'),dict(target=target,areas=areas))
 return updated
def setpin(tr,s,v):
 for ln in list(s.links):tr.links.remove(ln)
 s.default_value=v
def process(m,row,k,atlas,phase,datum,special,isdeck=False):
 tree=m.node_tree
 if not tree:return False
 active=next((n for n in tree.nodes if n.type=='OUTPUT_MATERIAL'and n.is_active_output),None)
 if not active:return False
 nodes=list(dict.fromkeys(n for n,path in leaves(active.inputs['Surface'])if n.type=='BSDF_PRINCIPLED'and n.id_data==tree))
 if not nodes:return False
 col=colarr(row['dye'])
 m.diffuse_color=col;m.roughness=row['rough'];m.metallic=row['metal']
 m['r181_kind']=row['kind'];m['r181_scan']=row['scan'];m['r181_origin']='display_inferred';m['r181_tint']=row['dye']
 for n in nodes:
    grp=tree.nodes.new('ShaderNodeGroup');grp.node_tree=atlas[row['scan']];grp.width=226
    grp.location=(n.location.x-318,n.location.y+280);grp.label=row['kind']+' · '+row['scan']
    src=n.inputs['Base Color'];norm=n.inputs['Normal'];pin=grp.inputs
    if special:
        att=make(tree,'Attribute',n.location.x-895,n.location.y+450,'分构件饰面');att.attribute_name='r181_local_coat'
        mix=make(tree,'MixRGB',n.location.x-622,n.location.y+475)
        mask=make(tree,'Math',n.location.x-706,n.location.y+739,'不受区域控制的面保持底色');mask.operation='GREATER_THAN';mask.inputs[1].default_value=.001
        feed(tree,mask.inputs[0],att.outputs['Fac']);feed(tree,mix.inputs[0],mask.outputs[0]);feed(tree,mix.inputs[1],col);feed(tree,mix.inputs[2],att.outputs['Color'])
        feed(tree,pin['底色'],mix.outputs[0])
    else:feed(tree,pin['底色'],col)
    isglass=row['kind']=='玻璃'
    if src.is_linked and not isglass:feed(tree,pin['原面'],src.links[0].from_socket)
    else:feed(tree,pin['原面'],col)
    if norm.is_linked and not isglass:feed(tree,pin['法线'],norm.links[0].from_socket)
    else:
        geo=make(tree,'NewGeometry',n.location.x-580,n.location.y+70)
        feed(tree,pin['法线'],geo.outputs['Normal'])
    for i,val in enumerate([row[x]for x in ('rough','weight','relief','scale')]+[phase,row['age'],datum,deterministic(k)*3.]):
        feed(tree,pin[i+3],float(val))
    feed(tree,n.inputs['Roughness'],grp.outputs[1]);feed(tree,n.inputs['Normal'],grp.outputs[2])
    if isdeck:
        flag=make(tree,'Attribute',n.location.x-925,n.location.y+1250,'仅朝天且可见的屋顶');flag.attribute_name='r181_exterior_top'
        top=tree.nodes.new('ShaderNodeGroup');top.node_tree=atlas['deck'];top.location=(n.location.x-663,n.location.y+1330)
        roof=colarr(PROFILES[k]['roof']);m.diffuse_color=roof
        for a,val in enumerate([roof,roof,None,.77,.40,.56,.80,phase,.79,datum,.3]):
            if val is not None:feed(tree,top.inputs[a],val)
        feed(tree,top.inputs[2],make(tree,'NewGeometry',n.location.x-880,n.location.y+950).outputs['Normal'])
        for j,end in enumerate((src,n.inputs['Roughness'],n.inputs['Normal'])):
            select=make(tree,'MixRGB',n.location.x-296,n.location.y+1280-j*240,'屋顶 / 室内')
            feed(tree,select.inputs[0],flag.outputs['Fac']);feed(tree,select.inputs[1],grp.outputs[j]);feed(tree,select.inputs[2],top.outputs[j]);feed(tree,end,select.outputs[0])
        m['r181_weather_plane']=True
        continue
    if isglass:
        # Retain the optical path of authored glass while giving a real transmissive interface to the former wall panes.
        prior=n.inputs['Transmission Weight']
        if not prior.is_linked and prior.default_value<.25:
            prior.default_value=.76
            n.inputs['IOR'].default_value=1.49
            setpin(tree,n.inputs['Metallic'],0.)
        g=make(tree,'MixRGB',n.location.x-291,n.location.y+505,'透光层 · 保留内景')
        feed(tree,g.inputs[0],.56 if k in ('000102','000113','000038')else .71)
        feed(tree,g.inputs[1],grp.outputs[0]);feed(tree,g.inputs[2],(.88,.954,.948,1.))
        feed(tree,src,g.outputs[0]);n.inputs['Coat Weight'].default_value=.22;n.inputs['Coat Roughness'].default_value=.12
        if m.name=='pane' or (k=='000289' and 'old-wing-window-bands' in m.name):
            pin['粗度'].default_value=.053;pin['浮雕'].default_value=.001
            # A straight-through term preserves diffuse daylight paths through paired thin panes.
            light=make(tree,'LightPath',n.location.x+25,n.location.y+685)
            trans=make(tree,'BsdfTransparent',n.location.x+283,n.location.y+460,'薄玻璃直透')
            trans.inputs[0].default_value=(.92,.955,.97,1.)
            factor=make(tree,'Math',n.location.x+255,n.location.y+706);factor.operation='MULTIPLY_ADD'
            feed(tree,factor.inputs[0],light.outputs['Is Camera Ray']);factor.inputs[1].default_value=-.49;factor.inputs[2].default_value=.92
            priorlinks=[ln.to_socket for ln in n.outputs[0].links]
            mix=make(tree,'MixShader',n.location.x+494,n.location.y+300)
            feed(tree,mix.inputs[0],factor.outputs[0]);feed(tree,mix.inputs[1],n.outputs[0]);feed(tree,mix.inputs[2],trans.outputs[0])
            for p in priorlinks:feed(tree,p,mix.outputs[0])
            active.location=(n.location.x+750,n.location.y+320);m['r181_thin_lite']=True
    else:
        feed(tree,src,grp.outputs[0])
        if row['metal']>0:setpin(tree,n.inputs['Metallic'],row['metal'])
        if row['kind'] in ('釉面','瓦垄釉面','坡面瓦','木作','细面砖'):n.inputs['Coat Weight'].default_value=.081;n.inputs['Coat Roughness'].default_value=.36
 return True
def run(file):
 k=Path(file).stem if file!=MASS else 'far';dst=OUT19/file
 s=op(OLD/file)
 q=read(DATA/'survey'/(Path(file).stem+'.json.gz'))
 assert q['mesh_hash']==geometry()
 atlas=bind(dst);seen=q['seen'].get('samples',{});result=[];unused=0
 info=FIRST.get(k,{})
 allroles={t['name']:t for g in info.values()for t in g}
 outer={t['name']:t for label,g in info.items()if '_Out_'in label for t in g}
 patch=accents(k,s,q);top=toproof(s,k)
 if k in CODES:
    _,ang=baseframe(k);datum=q['seen']['bounds'][0][2]+1.
 else:ang=0.;datum=-25.
 for m in list(bpy.data.materials):
    if m.library or m.name not in q['materials']:continue
    meta=q['materials'][m.name];v=seen.get(m.name,[0.]*5)
    if k!='far' and m.name not in allroles and not sum(v):continue
    row=recipe(k,m.name,meta,v,outer.get(m.name,allroles.get(m.name,{})),m.name in outer)
    if not row:continue
    hit=process(m,row,k,atlas,ang,datum,bool(patch),m.name in top)
    result.append(dict(name=m.name,source=meta['src'],prior=meta['color'],seen=v,changed=hit,**row))
 # Site survey never alters vertices, component origins, face assignment or slots.
 assert q['mesh_hash']==geometry()
 save19(dst)
 write(DATA/'result'/(k+'.json.gz'),dict(path=file,source=digest(OLD/file),result=digest(dst),slots=result,accents=patch))
 print('OK',k,len(result),len(patch),flush=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 for f in BFILES+[MASS]:
    if f.endswith('SCX339.blend'):continue
    if 'all'in args or Path(f).stem in [comp(c)for c in args]or (f==MASS and 'far'in args):run(f)
