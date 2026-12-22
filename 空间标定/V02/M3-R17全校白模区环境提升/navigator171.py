"""Single-file, offline scene and evidence navigator for the 296 frozen building parts."""
from phase171 import *
import csv,html,math,json,os,hashlib
from atlas17 import KEYS,O,COLOURS
from pathlib import PurePosixPath
ALIASES={
    '000003':'格兰堂 · 校史馆','000007':'旧化学北楼','000047':'南草坪餐厅','000067':'政治与公共管理学院 · 第一寄宿舍',
    '000072':'园中园','000074':'艺术学院','000098':'法学院 · 第三寄宿舍','000218':'康乐园餐厅',
    '000274':'同舟轩 · 校友之家','000276':'马应彪招待所 · 岭南学院','000278':'松涛园','000282':'本科生宿舍',
    '000283':'博士宿舍','000289':'第二教学楼','000291':'第一教学楼','000292':'第三教学楼','000288':'南校园图书馆',
    '000286':'北门东侧围合院楼','000284':'生命科学楼 1 号楼','000113':'中大科技园二期','000272':'学一饭堂 · 研究生饭堂','000130':'东区 168 栋'}
ALTERNATE={'000291':'一教 一教西门 一教西廊 第一教学楼','000289':'二教 389 地环大楼','000292':'三教',
  '000047':'南草坪西餐厅 南草坪咖啡厅','000049':'学人馆 学人堂 学人宾馆','000218':'小西湖 西区餐厅 609',
  '000038':'超泉','000295':'学活 熊德龙','000278':'松涛园食堂','000277':'新体育馆','000003':'格兰堂 校史馆',
  '000288':'南图 南校图书馆','000274':'同舟轩 校友之家','000074':'艺术学院 学院楼 104'}
ACTIVE={'000291':['L25','L26','L02'],'000218':['W09','W08','W11','W10','W12','W01'],'000283':['D06','D09'],
   '000295':['E07','E11','T01','E10'],'000091':['H12','H10','H06'],'000289':['N14'],'000004':['M01','M02'],
   '000049':['F01','N20'],'000288':['L01'],'000038':['N16'],'000011':['N01'],'000278':['N05'],'000277':['N05'],
   '000276':['N16'],'000051':['L25'],'000220':['S08'],'000094':['S03'],'000136':['H04'],'000047':['L26']}
NOTES={'000291':'西廊栏板、前柱、门阶、停车和树位按同址照片复核。廊后楼梯视线有时期和定位差异。',
       '000218':'临窗五柱、水面与桥体联合复核。西湖 11.78 米是场景推定高程。园南路对面存在待核屋面。',
       '000289':'西门平台补回与坡道相接的承托，旧名称随索引保留。',
       '000283':'室内设备和门厅按同栋功能核定。南廊饰面参照同楼北侧，日间值守灯按需开关。',
       '000091':'西侧树下有独立根盘补件。根际植物种类和位置为推定。',
       '000295':'开间和弧廊材质按同址历年照片核对。岸边石脚、湿润带宽度为推定。'}
ACTIVE.update({'000291':['L25','L26','L27','L28','L29','L02','L09'],'000282':['D10','D11','D12'],'000130':['D13'],
   '000137':['H13'],'000003':['H14'],'000218':['W10','W09','W11','W12'],'000113':['W13','W14'],'000129':['H01','H02'],
   '000284':['S11','S12'],'000295':['E07','E14','E15','E16','T01','E10'],'000091':['H10','H12','H06'],
   '000049':['N08','F01'],'000289':['N14','N15','N16'],'000288':['L05','L08','L10'],'000139':['H16'],
   '000067':['C01','C02'],'000273':['S05'],'000004':['H05'],'000038':[],'000276':[]})
NOTES.update({'000291':'对照西廊照片校正四根浅色方柱、栏板实缝、檐灯、台阶和停放带。南段高坡一侧加了退进的石勒脚。廊后梯位仍待同年代照片核实。',
    '000218':'对照湖侧长窗与五柱，修好桥南岸两处漏缝，北侧新步道避开三处树脚。11.78 米仅为显示水面。',
    '000091':'西、北两段原铺面由实网排草，西侧两株树在原有枝叶下连续接根。树形与地面磨损为推定。',
    '000113':'楼板、两条坡道、东与西梯井分别裁接。车位标线已收回板内。外坡最上端越过现有公共地表边界，校外未续接。',
    '000282':'地库顶面保留正常覆土。下方两条车槽加独立盖板和侧缘，局部净高仍待核。',
    '000295':'园东湖保留水线，西北岸补低石岸肩、背坡和林下层，使用 39 道剖面复核。真实水位未知。',
    '000129':'南侧下沉梯沿原踏步和挡墙处理，保留七级及梯外地面。','000139':'西面储物间下行梯重新清出。地下室入口有资料，台阶尺寸为推定。',
    '000130':'核查了十处首层阳台，仅东翼 EN2 和 ESH4 的台面需要给公共土面让位。',
    '000284':'124 厅补上东向吊顶收口，五排灯槽增加 35 组连接件。会议厅座面与吸声板参照同室资料。'})
def esc(x):return html.escape(str(x),quote=True)
def traced(q):
    kind=q['type'];r=q['coordinates']
    if kind=='GeometryCollection':return ''.join(traced(x) for x in q['geometries'])
    def ring(seq,close=False):
        return 'M'+' '.join('%.2f,%.2f'%(x,-y)for x,y,*_ in seq)+('Z'if close else'')if seq else ''
    if kind=='LineString':return ring(r)
    if kind=='MultiLineString':return ''.join(ring(c)for c in r)
    if kind=='Polygon':return ''.join(ring(c,True)for c in r)
    if kind=='MultiPolygon':return ''.join(ring(c,True)for loop in r for c in loop)
    return ''
def sceneindex():
    mp=read(R09/'冻结空间索引.json')
    payload=read(TAGS/'全校部件XY.json')
    summary=read(TAGS/'片区覆盖汇总.json')
    rows={r['part_id']:r for r in csv.DictReader((TAGS/'全校部件覆盖.csv').open(encoding='utf-8-sig'))}
    proof=read(TAGS/'单栋来源和组装签名.json')
    ps={p['code']:p for p in proof}
    air=dict()
    if STATIC.exists():
        def rank(p):
            return (0 if '场景实景复核'in p.parts and '实景回读'in p.name else 1 if '场景实景复核'in p.parts else 2,str(p))
        for q in sorted(STATIC.rglob('*.png'),key=rank):
            if '复核前记录'in q.parts or '原接合'in q.name or '原况'in q.name:continue
            if '场景实景复核'in q.parts and q.with_suffix('.json').exists() and read(q.with_suffix('.json')).get('whole_source')!=read(VER/'连续环境重开.json')['sha256']:continue
            j=q.stem.split('_')[0]
            if j not in ['A00','A01'] and '_'not in q.stem:continue
            air.setdefault(j,[]).append(q.relative_to(REV).as_posix())
    features=[];markers=[]
    bg='<path fill="#e1e8d7" stroke="#7b9580" stroke-width="1.8" d="'+traced(mp['terrain_clip_local_xy'])+'"/>'
    for u in mp['open_areas']:
        z=u.get('geometry_local') or u.get('shape')
        if z:bg+='<path d="'+traced(z)+'" fill="#d3ddbf" stroke="#c3cdb1" stroke-width=".8"/>'
    for u in mp['water']:
        bg+='<path d="'+traced(u['geometry_local'])+'" fill="#96c6ce" stroke="#6eadbf" stroke-width="1.3"/>'
    roads=''.join(traced(r['geometry_local'])for r in mp['roads'])
    bg+='<path d="'+roads+'" fill="none" stroke="#c6c8b6" stroke-linecap="round" stroke-width="5.2"/><path d="'+roads+'" fill="none" stroke="#fffdf5" stroke-linecap="round" stroke-width="3.3"/>'
    terms=[]
    for item in payload['features']:
        x=item['properties']
        z=x['part_id'][-6:];group=x['code'];r=rows[x['part_id']]
        nm=ALIASES.get(z,x['name'])
        if '南校园建筑 'in nm and group:nm=r['校方楼号']+' 栋'
        if nm.isnumeric() and group:nm+=' 栋'
        label=r['校方楼号']if r['校方楼号'].isdigit()and not nm.startswith(r['校方楼号']) else ''
        body=bool(group)
        field='主审白模' if x['status']=='accepted_white_model'else '既有白模' if body else '仅体量'
        note=x.get('note','')or ('身份待核'if not body else'')
        loc=ps.get(z,{})
        rec=dict(i=z,school=label,n=nm,base=x['name'],g=group,title=r['分区']or'',status=field,t=x['status'],
          part=x['part_id'],eid=x['entity_id'],geo=x['geometry_revision'],osm=r['osm_id'],
          stage=x['display'],extra=ALTERNATE.get(z,''),detail=NOTES.get(z,note),note=note,
          x=float(r['定位X_m']),y=-float(r['定位Y_m']),counts=x.get('records',{}),style=x.get('style',{}),
          blend=x.get('source',''),district=x.get('launch',''),shots=[fn for k in ACTIVE.get(z,[]) for fn in air.get(k,[])],
          check=('复核/实网格分库/'+z+'.json')if body else'',finish=bool(loc.get('verified')))
        features.append(rec)
        terms.append(dict(code=z,alias=nm,original=x['name'],number=r['校方楼号'],evidence=(loc.get('origin')or''),fields_changed=False))
        fill=COLOURS[group-1] if group else '#b6bda9'
        markers.append('<path class="part" data-id="'+z+'" d="'+traced(item['geometry'])+'" fill="'+fill+
                     '" stroke="'+('#9a6030'if x['status']=='queued'else'#28483f'if group else'#9ca58e')+'" stroke-width="'+('2.7'if x['status']=='queued'else'1.3')+'"><title>'+esc(nm)+' · '+z+'</title></path>')
    if summary.get('missing'):
        q=summary['missing'][0]
        x,y=q['local_xyz'][:2]
        features.append(dict(i='000297',g=0,school='',n='生命科学楼 2 号楼',base='缺失独立轮廓',title='',status='缺面',t='missing',
           part=q['part_id'],eid='—',geo='—',osm='—',stage='仅地址定位',x=x,y=-y,detail='现有资料支持建筑存在。问号只标示地址，尚未确认独立面。',note='定位点待核',
           counts={},style={},blend='',district='',shots=[],check='',finish=False,extra='生命科学楼2号楼'))
        markers.append(f'<g class="part missing" data-id="000297" transform="translate({x},{-y})"><circle r="14" fill="#fff" stroke="#b15c40" stroke-width="3"/><text y="7" fill="#b15c40" font-size="20" font-weight="bold" text-anchor="middle">?</text></g>')
    assert len(features)==297
    write(TAGS/'名称别称与出处.json',terms)
    dataset=dict(rows=features,zones=summary['zones'],palette=COLOURS,overview=OVERVIEW.name)
    out=ROOT/'campus_review171.html'
    text=out.read_text('utf-8').replace('@@MAP@@',bg+''.join(markers)).replace('@@BOOT@@',json.dumps(dataset,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
    outfile=REV/'南校园实景复核导航.html';outfile.write_text(text,'utf8')
    print('navigation',outfile.name,len(text),len(terms))
if __name__=='__main__':sceneindex()
