"""R17 local-coordinate street atlas and per-part evidence ledger. Local files only."""
from project17 import *
from views17 import KEYS
from shapely.geometry import shape
from shapely.geometry.polygon import orient
from collections import Counter
import csv,math,html
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
O=['north_lakes','east_residences','library_axis','west_courts','heritage_axis','east_lake_hill','west_lake_gate','southern_academic']
COLOURS=['#19657a','#98722f','#326f47','#7d6493','#a64e37','#478984','#7a7444','#4c608b']
LINE='#b4bcb1';LAND='#e7ebde';INK='#163632';MUTED='#506862';PAPER='#f7f5ee';BLOCK='#c0c6bd';WATER='#81bfca'
IMPL=ROOT/'装配/实网格'
ENV=ROOT/'园林/全校园林环境.blend'
GATE=PRE/'分区放行.json'
MAP=R09/'冻结空间索引.json'
def excel(path,rows):
    with path.open('w',encoding='utf-8-sig',newline='')as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
def catalog():
    led=read(LEDGER);index=read(INDEX);mp=read(MAP);gate=read(GATE)
    assert digest(LEDGER)==index['ledger_sha256']
    occupied={r['part_id']:g for g,x in gate['regions'].items() for c in x['parts'] for r in index['detailed'] if r['part_id'].endswith(c)}
    detailed={r['part_id']:r for r in index['detailed']}
    assert len(occupied)==len(detailed)==98
    allrecords={r['part_id']:r for r in led['parts']}
    assert len(allrecords)==296
    rows=[];geo=[];nav=[]
    for x in sorted(mp['mass_outlines'],key=lambda x:x['part_id']):
        key=x['part_id'];b=key[-6:];r=allrecords[key];outer=shape(x['shape']);point=outer.representative_point()
        detail=key in occupied;g=occupied.get(key)
        stage='仅体量'
        metrics={}
        if detail:
            assert x['part_id']==detailed[key]['part_id']and detailed[key]['geometry_revision']==r['geometry_revision']
            white=read(PRE/'白模保存复查'/(b+'.json'))
            amended=ROOT/'建筑/局部修订'/(b+'回读.json')
            if amended.is_file():
                info=read(amended)
                assert info['passed'] and info['white_parent_sha256']==white['white_sha256']
                assert info['library_sha256']==digest(amended.with_name(b+'.blend'))
                white['white_sha256']=info['library_sha256']
            progress=ROOT/'建筑/材质库/回读'/(b+'.json')
            cache=QA/'实网格分库'/(b+'.json')
            surf=read(progress) if progress.exists() else {}
            frozen=read(cache) if cache.exists() else {}
            finished=bool(surf.get('passed') and surf.get('white_source_sha256')==white['white_sha256'])
            compact=bool(finished and frozen.get('passed') and frozen['source']==surf['library_sha256'])
            stage='装配缓存重开' if compact else '材质库重开' if finished else '白模库重开'
            metrics=dict(white=white['white_sha256'],pbr=surf.get('library_sha256'),display=frozen['sha256'] if compact else None,updated_interior=white['active_interior'])
        gid=O.index(g)+1 if g else 0
        state=r['state'];nm=str(r.get('name')or x['name']or'待核建筑')
        flag='109 同实体及垂直关系待核' if b in ['000062','000279'] else '围合院楼身份待核' if b=='000286' else '沿用既有白模' if state=='existing_white_model' else '待核' if state=='queued' else ''
        rec={'part_id':key,'entity_id':r['entity_id'],'geometry_revision':r['geometry_revision'],'osm_id':r.get('osm_id',''),
        '索引名':nm,'登记状态':state,'显示工序':stage,'区号':gid or '','分区':KEYS.get(g,''),'定位X_m':round(point.x,3),'定位Y_m':round(point.y,3),'备注':flag,
        '可编辑源库':('建筑/材质库/'+b+'.blend') if metrics.get('pbr') else '','白模指纹':metrics.get('white',''),'材质库指纹':metrics.get('pbr',''),'整合指纹':metrics.get('display') or ''}
        rows.append(rec)
        geo.append({'type':'Feature','geometry':x['shape'],'properties':dict(part_id=key,entity_id=r['entity_id'],geometry_revision=r['geometry_revision'],name=nm,status=state,display=stage,group=g,code=gid,note=flag)})
        if detail:
            nav.append({'b':b,'n':nm,'id':key,'eid':r['entity_id'],'rev':r['geometry_revision'],'state':state,'g':gid,'group':g,'step':stage,'source':rec['可编辑源库'],'x':round(point.x,1),'y':round(point.y,1)})
    excel(SCOPE/'全校部件覆盖.csv',rows)
    write(SCOPE/'全校部件XY.json',{'type':'FeatureCollection','coordinates':index['coordinates'],'source':'R09 冻结空间索引，V01 局部米坐标，取轮廓内点索引。非新测轮廓。','features':geo})
    summary=dict(ledger=digest(LEDGER),assembly=digest(INDEX),reference=digest(MAP),states=Counter(x['登记状态']for x in rows),stages=Counter(x['显示工序']for x in rows),concepts='R17 片区编号指建模部件集合。图面是 GIS 轮廓，场景保存版按有效网格复查。',zones=[dict(index=i+1,group=g,title=KEYS[g],parts=gate['regions'][g]['parts']) for i,g in enumerate(O)],missing=led['missing_footprints'])
    write(SCOPE/'片区覆盖汇总.json',summary)
    return mp,geo,nav,summary
def polys(g):
    if g.geom_type=='Polygon':yield g
    elif hasattr(g,'geoms'):
        for sub in g.geoms:yield from polys(sub)
def lines(g):
    if g.geom_type in ['LineString','LinearRing']:yield g
    elif hasattr(g,'geoms'):
        for sub in g.geoms:yield from lines(sub)
@lru_cache(maxsize=60)
def font(z,bold):return ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if bold else '')+'.ttc',z)
def poster(mp,geo,nav,summary):
    w,h=2260,1590;img=Image.new('RGB',(w,h),PAPER);d=ImageDraw.Draw(img)
    def tx(x,y,v,size=22,colour=INK,bold=False,anchor='lt'):
        d.text((x,y),str(v),fill=colour,font=font(size,bold),anchor=anchor)
    def xy(u,v):return (round(870+.939*u),round(835-.939*v))
    def coords(s):return [xy(x,y)for x,y,*r in s.coords]
    def fill(g,col,line=None,thick=1,inside=LAND):
        for p in polys(g):
            d.polygon(coords(p.exterior),col,outline=line,width=thick)
            for hole in p.interiors:d.polygon(coords(hole),inside)
    tx(62,46,'南校园  /  白模与场地覆盖',49,INK,True)
    tx(63,121,'广州校区南校园     ·     既有建筑部件的项目索引     /     R17',23,MUTED)
    tx(2190,60,'98',53,INK,True,'rt');tx(2090,74,'详细白模部件',25,MUTED,False,'rt')
    d.line((62,170,2190,170),'#acc0b6',2)
    demarcation=shape(mp['terrain_clip_local_xy'])
    fill(demarcation,LAND,'#859d8a',2)
    for t in mp['open_areas']:fill(shape(t['geometry_local']),'#d8dfcb','#cad6be')
    for t in mp['water']:fill(shape(t['geometry_local']),WATER,'#79b2b8')
    for r in mp['roads']:
        if r['osm_id']=='way/262345156':continue
        for ln in lines(shape(r['geometry_local']).intersection(demarcation)):
            d.line(coords(ln),'#fbfaf4',5 if r.get('name')else 3,joint='curve')
    occupied=[]
    for feature in sorted(geo,key=lambda v:v['properties']['code']):
        a=feature['properties'];k=a['code']
        g=shape(feature['geometry'])
        hue=COLOURS[k-1] if k else BLOCK
        fill(g,hue,'#354e49' if k else '#acb5ad')
        if a['status']=='existing_white_model':
            for r in polys(g):d.line(coords(r.exterior),'#ecbf58',3)
        if a['status']=='queued':
            for r in polys(g):d.line(coords(r.exterior),'#b47439',2)
    m=summary['missing'][0];u,v=xy(*m['local_xyz'][:2]);d.ellipse((u-10,v-10,u+10,v+10),PAPER,'#ae573b',3);tx(u,v-1,'?',13,'#ae573b',True,'mm')
    # Anchors are part locations, not administrative zone centres.
    for k,bname in enumerate(['000049','000282','000288','000067','000129','000114','000218','000271']):
        a=next(s for s in nav if s['b']==bname);assert a['g']==k+1
        u,v=xy(a['x'],a['y']);u2=u+[-77,30,-55,-70,-74,70,55,-83][k];v2=v+[-36,85,63,51,58,45,-80,-39][k]
        d.line((u,v,u2,v2),COLOURS[k],3)
        d.ellipse((u2-23,v2-23,u2+23,v2+23),COLOURS[k],PAPER,3)
        tx(u2,v2-1,'%02d'%(k+1),22,'#ffffff',True,'mm')
    xx,yy=107,248
    d.polygon([(xx,yy),(xx-11,yy+44),(xx,yy+34),(xx+11,yy+44)],INK)
    tx(xx,yy-20,'N',20,INK,True,'mm')
    d.line((87,1464,275,1464),INK,3)
    for j in range(3):d.line((87+94*j,1459,87+94*j,1470),INK,3)
    tx(87,1476,'0',17,MUTED);tx(181,1476,'100',17,MUTED,False,'mt');tx(275,1476,'200 m',17,MUTED,False,'mt')
    left=1728
    tx(left,231,'八组连续场地',33,INK,True)
    tx(left,291,'按部件归组，圆标定位到代表建筑。',21,MUTED)
    for j,g in enumerate(O):
        y=376+j*76
        d.rounded_rectangle((left,y-6,left+53,y+35),8,COLOURS[j])
        tx(left+26,y+14,'%02d'%(j+1),20,'white',True,'mm')
        tx(left+76,y,KEYS[g],24,INK,True);tx(2182,y,len(summary['zones'][j]['parts']),24,INK,True,'rt')
    d.line((left,1000,2185,1000),'#c1cec1',2)
    for i,(label,col,qty) in enumerate([('台账通过的白模',INK,'97'),('格兰堂既有白模','#c39e49','1'),('仅体量 · 含 7 项候查',BLOCK,'198'),('水体轮廓',WATER,'6')]):
        y=1050+54*i;d.rectangle((left,y+4,left+21,y+25),col)
        tx(left+44,y,label,22);tx(2182,y,qty,23,INK,True,'rt')
    for j,s in enumerate(['橙边标示 7 个排队复核的部件。','问号仅定位生命科学楼 2 号楼。','109 栋重叠关系和围合院楼身份待核。','地图不表示整栋已通过环境验收。']):
        tx(left,1306+j*40,s,21,MUTED)
    d.line((62,1518,2190,1518),'#acc0b6',2)
    tx(63,1543,'V01 局部米制  /  EPSG:32649   ·   R09 冻结轮廓与中心线   ·   场景显示修订独立核对',19,MUTED)
    tx(2190,1543,'SYSU   /   2026.12',19,MUTED,True,'rt')
    img.save(SCOPE/'全校白模覆盖.png',optimize=True)
if __name__=='__main__':poster(*catalog())
