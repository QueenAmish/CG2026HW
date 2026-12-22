import sys,bpy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from finish18 import *
from shader_walk171 import colors
from collections import Counter
import gc
R=read(CHECK/'原材质逐面.json.gz')
# Dominant brick and roof accent. First entry only applied to the named masonry surface.
COL={
 '001':('a25443','b2b4b0'),'006':('a66754','435951'),'007':('aa6c55','4d5957'),
 '024':('ba8065','858884'),'047':('9e6650',None),'064':('b98269','868780'),
 '070':('995441','485752'),'091':('825743','565550'),'094':('b98770','8d8985'),
 '122':('a5604e','8d8980'),'130':('b57660','7a7871'),'141':('985844','625f57'),
 '173':('995744','716e64'),'223':('bd8267','797574'),'267':('ab705c','585c57'),
 '268':('8e5141',None),'270':('9b5746','6f6b60'),'272':('b99b81','495252'),
 '291':('c6bdb0',None),'292':('ac624d','767875'),'294':('9e5541','777b74'),
 '278':('994e3c',None)}
def neutral(v):return max(v[:3])-min(v[:3])<.20
def name(m):
 z=m.get('r17_source_surface')
 return str(getattr(z,'name',m.name)).lower()
def kind(m):
 x=m.name.split()
 return x[2] if len(x)>3 and x[0]=='R17' and x[1].isdigit() else ''
def finish(m,k,role,summary):
 t=name(m);k=k[-3:];f=kind(m);s=t.split()[-1].lstrip('/');c=tuple(m.diffuse_color)
 out='';tint=None
 if role=='场地':
    txt=m.name
    if '支路与步行硬地' in txt or '临水石面' in txt or '岸壁与桥体' in txt or '铺面' in txt or '压顶' in txt or '齐平石边' in txt or '花岗岩' in txt or '石阶' in txt or '步道' in txt:return 'stone',None
    if '沥青' in txt or '车行面' in txt or '车道' in txt:return 'pavement',None
    if '引道砖' in txt or '人行砖'in txt:return 'ceramic',None
    if '运动场 · 按实地分区' in txt:return 'rubber',None
    if '足球草面' in txt:return 'pitch','688441'
    if '跑道低对比' in txt:return 'rubber','b25942'
    if '参考标线' in txt:return 'wall','ece9dc'
    return '',None
 if role=='体量':
    for w,key in [('墙身','washed'),('屋面','stone'),('檐缘','wall')]:
        if w in t:return key,None
    return '',None
 if role=='英东':
    if s.endswith(('rubber','apron','timing','matTop'.lower(),'pads')):return 'rubber',None
    if s.endswith(('grass0','grass1')):return 'pitch',None
    if s.endswith(('standred','standblue','standgold','plaster','whitewall','presswall')):return 'washed',None
    if s.endswith(('concrete','plinth','greyroof','slate','skirt')):return 'stone',None
    return '',None
 if role=='接驳':
    return ('stone' if re.search('入户实铺|踏步石|校道边|灰砖|路缘|板材|花岗岩|仿石|硬地',t) else ''),None
 if re.search('glass|glaz(ing|e_panel)|window_clear|\bpane\b|\bclear|玻璃|透明',t) or f.startswith('r16_glass'):return 'glass',None
 if re.search('wood|walnut|oak|joinery|teak|veneer|panelling|timber|木|veneered',t) or f=='wood':return 'timber',None
 if f in ('metal','polymer','cloth','joint') or re.search('mortar|frame|ac_unit|rail|text|louver|门牌|标牌|metal|steel|glass|\blamp|无光|light_source',t):return '',None
 if f in ('roof','glazed','coated_roof')or re.search('roof|terracotta|ridge|瓦',s):
    if k in COL and neutral(c)and f not in ('glazed','coated_roof'):tint=COL[k][1]
    return 'ceramic' if f=='glazed'or 'ridge'in s or '瓦'in s else 'washed',tint
 if f in ('brick',) or re.search(r'^(brick.*|masonry|fired|alternate_brick|clay|terra|砖面|红砖)$',s) or (k in COL and s in ('alt','masonry')) or (k=='278'and s=='shell') or (k=='292' and s=='facing'):
    if k in COL and (neutral(c)or k in ('268','278')):tint=COL[k][0]
    # preserve real geometry course edges; alternate brick is a second kiln shade
    if s=='alt' and tint:tint=''.join('%02x'%int(v*.925)for v in bytes.fromhex(tint))
    built=summary and (summary['area']/max(1,summary['faces'])<.105 or summary['large_faces']<.02*summary['faces'])
    if built or s=='alt' or not summary or k=='291':return 'ceramic',tint
    return ('oldbrick' if k in ('070','091','129','139','067','049','218','037') else 'masonry'),tint
 if f in ('tread','stone','granite','tile') or re.search('slab|stone|pav|tile|cladding|concrete|granite|plinth|rock|tread|base|step|floor|path|terrazzo|walk|sill|cap|precast|site|basalt|ashlar|structure|pebble|pit|脚|台阶|墙脚|铺',s):return 'stone',None
 if f in ('paint','lining','soffit') or re.search('shell|wall|plaster|interior|cream|facing|structure|trim|outer|band|lining|ceiling|stucco|pier|ground|grade|soffit|cornice|pilaster|balcony|fascia|reveal|screen|白墙|勾缝|墙',s):return ('washed' if s in ('facing','band','pier','balcony','pilaster')else 'wall'),None
 return '',None
def overlay(m,atlas,slug,tint,blank,role):
 tree=m.node_tree
 if not tree:return False
 n=next((x for x in tree.nodes if x.type=='BSDF_PRINCIPLED'and x.outputs[0].is_linked),None)
 if not n:return False
 col=n.inputs['Base Color'];rough=n.inputs['Roughness'];norm=n.inputs['Normal']
 if blank:
    col.default_value=tuple(m.diffuse_color)
    if not rough.is_linked:rough.default_value=max(.26,min(.82,m.roughness))
    if max(abs(t-.8)for t in col.default_value[:3])<.0001:col.default_value=rgb('c0b7a6')
 if slug=='glass':
    m.diffuse_color=(.126,.188,.199,1.)
    if not col.is_linked and not n.inputs['Transmission Weight'].is_linked and n.inputs['Transmission Weight'].default_value<.1:
        col.default_value=(.29,.39,.407,1.)
        n.inputs['Transmission Weight'].default_value=.38
        rough.default_value=.235
    return False
 if not slug:return False
 if not col.is_linked:m.diffuse_color=tuple(col.default_value)
 if tint:
    t=rgb(tint)
    src=next((a for a in tree.nodes if a.type=='GROUP'and a.inputs.get('Color Target')),None)
    if src:
        src.inputs['Color Target'].default_value=t
        src.inputs['Color Mix'].default_value=.93
    elif not col.is_linked:col.default_value=t
    m.diffuse_color=t;m['r18_finish_color']=tint
 group=tree.nodes.new('ShaderNodeGroup');group.node_tree=atlas[slug];group.label='R18 · '+slug
 group.location=(n.location.x-310,n.location.y+280);group.width=225
 for i,v in enumerate((col,rough,norm)):
    if v.is_linked:feed(tree,group.inputs[i],v.links[0].from_socket)
    elif i<2:feed(tree,group.inputs[i],v.default_value)
    else:
        geo=make(tree,'NewGeometry',group.location.x-220,group.location.y-285)
        feed(tree,group.inputs[i],geo.outputs['Normal'])
    feed(tree,v,group.outputs[i])
 wear={'ceramic':(.20,.48),'wall':(.21,.36),'washed':(.26,.40),'timber':(.25,.50),'stone':(.19,.33),'masonry':(.56,1.04),'oldbrick':(.64,1.10),'rubber':(.42,.96),'pavement':(.57,1.05),'pitch':(.42,.78)}
 strength,relief=wear[slug]
 # Gentle ageing, honour existing calibrated surface. Keep metal flashings and legible signage separate.
 scale=.965 if slug in ('pitch','rubber','masonry','oldbrick') else (.945 if role=='场地' else .92)
 if role=='体量':scale=.89
 if slug=='wall' and 'ceiling' in name(m):scale=.985;strength=.095
 if role=='场地'and slug=='rubber':strength=.17;relief=.46
 for i,a in enumerate((scale,strength,relief,1.0)):group.inputs[3+i].default_value=a
 if slug in ('wall','washed','ceramic','stone','timber','pavement'):
    m.diffuse_color=tuple(t*scale for t in m.diffuse_color[:3])+(1.,)
 m['r18_image_response']=slug;m['r18_projection']='world_m';return True
def process(f,role,source=None):
 path=DST/f; k=path.stem
 s=op(source or REV/f)
 data=R.get(k,{})
 active={i['name']:i for g in data.values()for i in g}
 atlas=linked(path)
 log=[];count=Counter()
 for m in list(bpy.data.materials):
    if m.library or not m.node_tree:continue
    if role=='高模' and m.name not in active:continue
    shader=colors(m);blank=any(x['status']=='neutral_default'for x in shader)
    slug,tint=finish(m,k,role,active.get(m.name))
    if role in ('高模','拱廊') and not slug and m.name in active and active[m.name]['area']>125 and not re.search('iron|metal|rail|pipe|steel|frame|window|clear|joint|mortar|铝|玻璃|glass|louver|text|seal|lamp|light|garden|tree|grass|soil|turf',name(m)):
        slug='wall'
    if slug or blank:
        hit=overlay(m,atlas,slug,tint,blank,role)
        count[slug if hit else ('glass' if slug=='glass'else 'diffuse')]+=1
        log.append([m.name,slug,tint,blank,hit])
 for screen in bpy.data.screens:
    for a in screen.areas:
        if a.type=='VIEW_3D':a.spaces.active.shading.color_type='MATERIAL'
 if role=='英东':
    for o in list(bpy.data.objects):
        if o.type=='CAMERA':bpy.data.objects.remove(o,do_unlink=True)
    for o in bpy.data.objects:
        if o.name.startswith('YD.'):
            o['r18_usage']='permanent' if o.name not in bpy.data.collections['Field.Temporary'].objects else 'event'
            if o['r18_usage']=='event':o.hide_render=True;o.hide_viewport=True
    s.camera=None
 if role=='场地':
    from ground18 import optimize
    optimize(s)
 save(path)
 write(D/'surface'/(k+'.json'),dict(file=f,role=role,log=log,counts=count))
 print('saved',k,count,flush=True)
if __name__=='__main__':
 args=sys.argv[sys.argv.index('--')+1:]
 if 'build' in args:
    for f in FILES:
        if '实网格' in f or '新增入图库' in f:
            if 'resume' in args and (D/'surface'/(Path(f).stem+'.json')).exists():continue
            process(f,'高模')
    process('装配/原位体量与屋面.blend','体量')
    process('装配/英东运动场.blend','英东',TRACK)
    process('装配/松涛园弧廊.blend','拱廊',D/'拱廊.blend')
 elif 'terrain' in args:process('装配/南校园地表与景观.blend','场地')
 else:
    for k in args:process('装配/实网格/'+k+'.blend','高模')
