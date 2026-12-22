from profiles19 import *
import hashlib
FIRST=read(CHECK/'原材质逐面.json.gz')
def deterministic(text):
 return int(hashlib.sha256(text.encode()).hexdigest()[:8],16)/4294967296.
def shade(hex,factor):
 return ''.join('%02x'%min(255,max(0,round(j*factor)))for j in bytes.fromhex(hex))
def recipe(k,sh,material,seen,rec,ext):
 old=material['color'];r,g,b=bytes.fromhex(old);sat=max(r,g,b)-min(r,g,b);avg=(r+g+b)/3
 name=material['src'].lower().strip()
 t=name.split(' ')[-1].strip('/').replace('gym369_','')
 if '.' in t and t.split('.')[-1].isdigit():t=t.rsplit('.',1)[0]
 role=sh.split(' ')[2]if sh.startswith('R17 ')and len(sh.split(' '))>=4 else ''
 typ=material.get('tag')or ''
 use=ext and sum(seen)>6;top=seen[0];side=sum(seen[1:])
 r1=deterministic(k+'/'+sh);interior=not use
 area=rec.get('area',0)
 def result(label,hex,scan,rough,amount=.23,relief=.45,scale=1.,metal=0.,age=.52):
    return dict(kind=label,dye=hex,scan=scan,rough=rough,weight=amount,relief=relief,scale=scale,metal=metal,age=age)
 def glass(color,kind='玻璃'):
    return result(kind,color,'ceramic',.137,.026,.006,.36,0.,.13)
 def metal(col,shiny=False):
    return result('金属件',col,'ceramic',.311 if shiny else .43,.092,.075,2.1,.73 if shiny else .45,.21)
 def slab(col):
    return result('石作',col,'trowel',.683,.285,.55,1.04)
 def paint(col):
    return result('矿物粉刷',col,'render',.754,.25,.35,1.,0.,.61 if use else .22)
 def wood(col):
    return result('木作',col,'varnish',.47,.39,.36,1.41,0,.27)
 def deck(col):
    return result('防水屋面',col,'deck',.77,.41,.65,.75,0,.95)
 def tile(col):
    return result('细面砖',col,'facade',.59,.38,.65,1.62,0,.67)
 def cloth(col):
    return result('织面',col,'linen',.87,.36,.53,1.12,0.,.12)
 if k=='far':
    if '墙身'in sh:return result('体量墙身',old,'render',.77,.25,.45,.75,0,.78)
    if '檐缘'in sh:return paint(shade(old,.93))
    if '屋面'in sh:return deck(shade(old,.88 if avg>139 else .98))
    if '砂浆'in sh:return slab(shade(old,.88))
    if '窗间铝'in sh or '框'in sh:return metal('5d645e')
    if '窗区'in sh:return result('远景窗板',shade(old,.86),'ceramic',.26,.10,.06,.6,.24,.2)
    return
 if k=='SCX339':return
 a=PROFILES[k];wall,roof,frame,trim,age=[a[n]for n in ('wall','roof','frame','trim','age')]
 def brick(col):
    real=rec.get('faces',0)>300 and area/max(rec.get('faces',0),1)<.108
    if real or 'detail'in t or t=='alt':
        return result('实砌陶面',col,'glaze',.773,.315,.54,1.8,0,age)
    return result('平墙砖砌',col,'strips' if k in ('000220','000283','000282','000074','000294','000268','000284','000296') else 'clay',.742,.535,.94,.97,0,age)
 def mainwall():
    if a['style']=='B':return brick(wall)
    if a['style']=='T':return tile(wall)
    return result('外墙粉刷',wall,'render',.73,.287,.42,1.25,0,age)
 def above():
    if a['mode']=='M':return result('涂装金属顶',roof,'ceramic',.406,.17,.18,.77,.33,.63)
    built=rec.get('area',.01)/max(rec.get('faces',1),1)<.24 and rec.get('faces',0)>800
    if a['mode']=='V':
        return result('瓦垄釉面'if built else'坡面瓦',roof,'glaze'if built else'tile',.47,.26 if built else .46,.53 if built else 1.12,1.08,0.,age)
    return deck(roof)
 # Glass and metal stay distinct from painted openings. Pane is a glass infill, never lime plaster.
 if any(s in t for s in ('glass','glazing','glasspane','clear-','frost','玻璃'))or t=='pane' or t=='glaz' or t.endswith('_pane'):
    if 'lamp'in t:return
    glasscol={'000102':'4c7c88','000113':'3c6375','000038':'3e6d60','000271':'3d6975','000291':'48646e','000273':'765b3d','000278':'38505a','000289':'415863'}.get(k,'52686b' if ext else '859698')
    return glass(glasscol)
 if (re.search(r'(^|[_-])(light|led|emit|bulb|neon|lamp)([_-]|$)',t) and t not in ('roof_light','stone_light','tile_light','brick_light'))or re.search('发光|灯芯|导光|灯罩|光源',name):return
 if any(w in t for w in ['garden','planted','vegetation','tree_top','grass'])or t=='plant':return result('天台种植', '657545','glaze',.83,.49,1.,.77)
 if 'skylight'==t or t=='tint':return glass('5b7375')
 if t in ('seal','gasket','joint_dark'):return result('胶条','40443f','ceramic',.61,.12,.14,2.,0.,.14)
 if 'binding' in t or t.startswith('book')or t in ('paper','bookcloth','magazine','textblock'):
    idx=int(deterministic(sh+name)*5)%5
    return result('书纸与封面','ded1b2' if 'paper'in t or 'textblock'in t else (old if sat>=30 else ['8a5042','806541','395754','656245','44566a'][idx]),'linen',.723,.15,.19,1.4,0.,.09)
 if t in ('birch','timber_light','board_oak','slats'):return wood('b2875f')
 if t in ('board','wall_white','wall_band','panel','rest_panel','plank','partition_wall'):
    return paint(trim if use else 'd8cdb6')
 if t in ('wool','mint','flint','velvet','fleece','fabric_cover')or 'textile'in t:return cloth(old if sat>15 else ('9d7156' if 'stage'in t else '879392'))
 if t=='zinc' or t=='post':return metal('838985')
 if re.search(r'(^|[_-])(curtain|linen|sofa|cloth|fabric|upholstery|pillow|seat_pad|carpet|cushion|bedding|mattress)([_-]|$)',t)and 'curtain_wall' not in t:
    return cloth(old if sat>29 else ('aeb3a0'if 'curtain'in t else '805849'if k=='000135'else '81918c' if r1<.4 else'bead8e'))
 if re.search('letter|inscription|sign_text|校名字|铭牌|题字',t):
    return metal('c59954',True)if k in ('000296','000220','000295') else None
 if any(a in t for a in ('teak','wood','veneer','walnut','panelling','timber','laminate','joinery','oak','desk','cabinet','桌','书架','木')) or role=='wood':
    return wood(old if avg<140 and sat>28 else '674130' if ('frame'in t or use) else ('ad845a'if r1>.45 else '976b49'))
 if t in ('window','sash','mullion','frame','grille','louver','grill','fenestration','shutter','aluminum','steel_frame','metal_frame','aluminium','iron','vent','frames','栏栅')or any(z in t for z in ('window_frame','grille_','steel_frame')):
    if t in ('frame','window','sash','shutter')and a['mode']=='V'and k not in ('000278','000296'):return wood(frame)
    return metal(frame)
 if t in ['rail','guard','pipe','steel','railing','hardware','silver','ironwork','brass','bronze','screen_frame','metal','tin','fittings']or role=='metal':
    if t=='brass' or t=='bronze':return metal('957247',True)
    if t=='pipe':return metal('a3a398')
    return metal(old if avg<126 and sat>15 else ('818681'if 'rail'in t else frame))
 if t in ('appliance','mechanical','ac','equipment','cabinetry','machine','service','housing'):
    return result('设备漆面','b5b7ad' if avg>155 else '747d78','ceramic',.49,.17,.15,1.6,.24,.41)
 if t=='door':return wood('7a5140')if a['mode']=='V'or interior else metal('576764')
 if t in ('dark','shadow','reveal','seam','black','void','recess'):return paint(old if avg<120 else '524f48')
 # Later small red-brick residences already carry individually matched palettes and edge joints.
 if a['style']=='K' and material['image']:return
 if 'terrain_edge'in t or 'grade'in t or 'site'in t or t in ['ground','road','path','paver','paving','walk','court','terrace','exterior_floor']:
    if 'road'in t:return result('车行面','625f57','aggregate',.865,.48,.86)
    if 'edge'in t or 'grade'in t or t in ('site','ground'):return slab('928876')
    return result('门前铺地','b2a590' if a['mode']=='V'else'aca99f','granite',.69,.32,.58,.64)
 if t in ('bed','seat_shell','seat','bench','stool','chair','furniture','chair_body','chair_back'):
    if 'seat'in t:return cloth(old if sat>20 else '695b4c' if k!='000135'else '91483d')
    return wood('ac805a')
 if t in ('ceiling','soffit','underside','eave','eaves','eave_white','lining_cut','interior','inner','lining','wall_inside','interior_wall','partition','plaster_int','inner_wall')or t.endswith('_inside'):
    if k=='000220'and t=='lining_cut':return paint('dbc59f')
    if k=='000135' and ('lining' in t):return wood('996b48')
    return paint('d5ccb6' if 'interior'in t or t=='inner' else 'dfd8c9')
 if t=='collector':return metal('304d55',True)
 if k=='000113':
    if t=='screen':return metal('303e48')
    if t=='wall' and use:return result('深灰石面','545d61','trowel',.65,.38,.46,1.)
    if t=='stone'and use:return slab('bfbdb2')
 if k=='000102' and t in ('porcelain','pavilion') and side>80:return tile('c1aa99' if t=='porcelain'else'b99076')
 if k=='000295'and t in ('tower_tile','tile','tile_red','ceramic','tile_light')and use:return tile('b76653'if 'tower'in t else 'c58470')
 if k=='000291'and t in ('cream','masonry','outer','tile'):return mainwall()
 if k=='000291'and t=='red-rail':return metal('8a453a')
 if k=='000296' and t=='tile':return slab('ac9d8b')
 if k=='000273'and t=='stucco'and not (role=='roof' and top>side):return tile('c67c61')
 if k=='000284'and t=='dark':return metal('494742')
 if k=='000220' and t in ('stone','trim')and side>200:return slab('d8cbb4')
 if k=='000220'and t=='canopy':return slab('b8aa90')
 if k=='000282' and t=='paint':return paint('d7c8ae')
 if k=='000278' and t in ('slab','plaster','concrete'):return slab('c0b7a5')
 if k=='000283' and t=='wall' and side>140:return paint('d2b89e')
 if k=='000037'and 'brick'in t:return tile('c38a69')
 if k=='000009' and t=='tile'and side>top:return paint('c2996f')
 if k=='000271'and t=='brick':return tile('d6cdb8')
 if k=='000268'and t=='concrete'and top>side:return above()
 if k=='000290'and t=='rib':return metal('44665a')
 # Roof, membrane, ridge tiles, coloured metal. Cap material used on fascia alone stays pale.
 topcoat=(role in ('roof','glazed','coated_roof')or t.startswith(('roof','ridge','pantile','membrane'))or t.endswith('_roof')or t in ['tiles','tiles_dark','glaze','slate','facia','tile_alt','tile_rib','tile_light'])and 'soffit'not in t
 if a['mode']=='V'and (t=='tile'and top>4 or t=='deck'and top>180):topcoat=True
 if t in ('precast','concrete','deck','slab','tile','structure','paving','porcelain')and top>185 and top>side*1.18 and not (k=='000291' and t=='precast'):topcoat=True
 if k=='000291'and t=='precast'and top>640:topcoat=True
 if k=='000289'and t=='plaster':return paint('b37559')
 if topcoat:
    if ('trim' in t or t in ('band','concrete','shell','coping','soffit')) and top<180:return slab(trim)
    if a['mode']=='K':return deck(old)
    return above()
 if ('mortar'in t or t.endswith('joint')or role=='joint') and 'arch'not in t:
    return result('砌缝基面',shade(wall,1.18)if a['style']=='B'and side>45 else 'a59681','trowel',.815,.27,.62,1.45)
 if t in ('alt','brick_alt','brick_light')and a['style']=='B':return result('砖色级差',shade(wall,1.10 if 'light'in t else .93),'glaze',.77,.28,.45)
 if role=='brick'or t in ('brick','brick_detail','masonry','brickx','cladding','brickwork','brick_red','wall_brick','exterior_brick','exterior','clay','terra','fired') or t.endswith('_brick'):
    return mainwall()
 if t in ('wall','walls','wall_outer','stucco','plaster','panels','facade','exterior_wall','facing','paint','shell','outer_wall','porcelain','wall_finish','cream','wall_ext')or t.endswith('_wall'):
    if not use:return paint('ddd3c2')
    if k=='000282' and t=='wall':return paint('d5c5ae')
    if k=='000284'and t=='plaster':return paint('d6cab1')
    return mainwall()
 if t in ('band','pilaster','cornice','sill','coping','lime','edge','lintel','cap','stone_light','trim','ivory','structure','white','precast','border','fine','balcony','plinth_finish','concrete','canopy','parapet'):
    return slab(trim if use else 'c4bda9')
 if t in ('plinth','base','stone_dark','earth','foundation','stone_soft','toe'):return slab('867e6c' if a['mode']=='V' else '888982')
 if t in ('floor','stairs','stair','tread','riser','slab','tile','stone','granite','ground','basalt','deck','floor_alt','tile_floor') or role in ('stone','granite','tile','tread'):
    if t=='stone'and side>105 and side>top*.8:return slab('c7b99f'if a['mode']=='V'else 'c2bcaa')
    return result('踏面与楼板', 'b9b09f' if interior else ('b2ab99' if t in ('tile','granite','stone')else'a49f94'),'granite'if t in ('floor','floor_alt','slab','tile') else 'trowel',.55 if interior else .66,.25,.41,.92)
 if use and not material['image'] and avg>136 and sum(seen)>20:return paint('bdb3a0')
 return
