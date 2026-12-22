"""R17.1: keep the full frozen GIS map and resolve every delivery path to this revision."""
from phase171 import *
from atlas17 import O,COLOURS,LINE,LAND,INK,MUTED,PAPER,BLOCK,WATER,KEYS,MAP,GATE,excel
import atlas17,csv,re,shutil,os
from shapely.geometry import shape
from PIL import Image,ImageDraw,ImageFont
from functools import lru_cache
from collections import Counter
def tables():
    # Atlas17 reads R17, including its intervening approved mesh amendments. Never write there.
    interim=TEMP/'地图只读中转'
    interim.mkdir(exist_ok=True)
    atlas17.SCOPE=interim
    # Subsequent work assignments must not retroactively alter the signed R09 atlas.
    if digest(LEDGER)!=read(INDEX)['ledger_sha256']:
        snapshot=TEMP/'R09签名台账正本.json'
        assert digest(snapshot)==read(INDEX)['ledger_sha256']
        atlas17.LEDGER=snapshot
    mp,geo,nav,summary=atlas17.catalog()
    fields=read(interim/'全校部件XY.json')
    listed=list(csv.DictReader((interim/'全校部件覆盖.csv').open('r',encoding='utf-8-sig')))
    views={v['b']:v for v in nav}
    data={k['properties']['part_id'][-6:]:k for k in fields['features']}
    lights=read(ROOT/'建筑/室内照明/全校灯具与房间索引.json')
    age={f['部件尾号']:f for f in csv.DictReader((ROOT/'建筑/逐栋材质与维护.tsv').open(encoding='utf-8-sig'),delimiter='\t')}
    sources=read(INDEX);detail={v['part_id'][-6:]:v for v in sources['detailed']}
    aggregates=Counter();maxerror=0.;proof=[]
    amended={}
    site=read(VER/'连续环境重开.json')
    assert site['passed'] and site['sha256']==digest(SURF)
    for row in listed:
        b=row['part_id'][-6:];hill=data[b]['properties']
        row.update({'校方楼号':'','分区场景':'','R17父库指纹':'','来源白模档案':'','构件定位指纹':'','外观面数':'','室内面数':'','可编辑修订件':'','原逐栋资料待核':'','库间最大坐标误差_m':'','分区实网格复验':'','本轮单栋直接派生':''})
        if b not in views:continue
        old=read(PRE/'白模保存复查'/(b+'.json'))
        v=views[b];k=v['group']
        entry=read(OBJECTS/'回读'/(b+'.json'))
        packed=read(VER/'实网格分库'/(b+'.json'))
        src=detail[b];geo_hash=entry['library_sha256'];cache=packed['sha256'];mapping=packed['lookup_sha']
        assert packed['passed'] and entry['passed'] and packed['source']==geo_hash
        assert digest(OBJECTS/(b+'.blend'))==geo_hash and digest(LIBS/(b+'.blend'))==cache
        assert digest(SHAPES/(b+'.json.gz'))==mapping
        if b=='000102':
            assert digest(ROOT/entry['source'])==entry['parent_sha']
        else:assert row['材质库指纹']==entry['parent_sha'],(b,row['材质库指纹'],entry['parent_sha'])
        assert row['白模指纹']
        inside,outside=packed['inside'],packed['outside']
        error=max(inside['max_position_error'],outside['max_position_error'])
        maxerror=max(maxerror,error)
        answer=read(VER/'装配复验'/(k+'.json')) if (VER/'装配复验'/(k+'.json')).is_file()else {}
        receiver=read(VER/'装配记录'/(k+'.json')) if answer else {}
        signed=bool(answer.get('passed')and receiver.get('inputs',{}).get(b)==cache and b in receiver.get('interiors',[])and
              receiver.get('source')==answer.get('exterior_source_signature')==site['sha256']and
              receiver['sha256']==answer['sha256']and answer['local_contact'].get('L25_sill',{}).get('passed')and
              answer['local_contact'].get('E07_shore',{}).get('passed'))
        stage='分区重开核实' if signed else '单库重开核实'
        updates=entry.get('change_ids',[])
        for label,c in [('外观原网格数',outside['meshes']),('室内原网格数',inside['meshes']),('外观面数',outside['faces']),('室内面数',inside['faces']),('可编辑修订数',len(updates)),('光学槽',entry.get('optical_slots',0)),('表面调整槽',entry.get('individual_styling',0))]:
            aggregates[label]+=c
        if updates:amended[b]=updates
        p=age[b]
        rep=f"分区/{v['g']:02d}_{KEYS[k]}.blend"
        nm=p['校方楼号'].strip().replace('待核','待核')
        row.update({'校方楼号':nm,'分区场景':rep,'R17父库指纹':row['材质库指纹'],'来源白模档案':src['source'],'材质库指纹':geo_hash,
                        '整合指纹':cache,'构件定位指纹':mapping,'外观面数':outside['faces'],'室内面数':inside['faces'],
                        '可编辑修订件':len(updates),'原逐栋资料待核':p['待核'],'库间最大坐标误差_m':round(error,8),'分区实网格复验':'通过'if signed else'尚未签收',
                        '本轮单栋直接派生':'是'if row['材质库指纹']!=geo_hash else'沿用上轮','显示工序':stage})
        hill.update(edition='R17.1',display=stage,school=nm,launch=rep,source=row['可编辑源库'],
                    records=dict(outer=outside['faces'],inner=inside['faces'],rooms=old['rooms_from_register'],delta_m=round(error,8)),
                    assembly_key=cache,editable_key=geo_hash,style={k:p[k]for k in ('展示时期或建造记录','维修或更新依据','室外设计依据','代表室内','待核')})
        v['step']=stage
        proof.append(dict(code=b,origin=src['source'],origin_sha256=src['source_sha256'],r17_parent=row['R17父库指纹'],actual_parent=entry['parent_sha'],pbr=geo_hash,editable_changes=len(updates),lookup=mapping,joined=cache,display_group=k,verified=signed))
    assert len(views)==98 and len(proof)==98 and len(data)==len(listed)==296 and maxerror<.0002
    summary['stages']=Counter(x['显示工序']for x in listed)
    summary.update(edition='R17.1',inherited_light_candidates=lights['registered_positions'],totals=aggregates,peak_package_error=maxerror,
        reference_before_join='R09 空间索引、原白模接件和单栋复核凭据。当前楼栋形状按场景显示版本单独标注。',ongoing=True)
    excel(TAGS/'全校部件覆盖.csv',listed);write(TAGS/'全校部件XY.json',fields)
    write(TAGS/'片区覆盖汇总.json',summary);write(TAGS/'单栋来源和组装签名.json',proof)
    write(TAGS/'本轮构件改动.json',amended)
    print('coverage',summary['stages'],summary['totals'],maxerror,flush=True)
    poster(mp,geo,nav,summary)
    return mp,fields,nav,summary,listed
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
    tx(62,46,'南校园  /  分区与白模索引',49,INK,True)
    tx(63,121,'广州校区南校园     ·     既有建筑部件的项目索引     /     R17.1',23,MUTED)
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
    img.save(TAGS/'全校白模覆盖.png',optimize=True)

if __name__=='__main__':tables()
