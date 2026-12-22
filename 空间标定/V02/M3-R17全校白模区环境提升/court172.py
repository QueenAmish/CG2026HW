"""Survey-led access for 340, 346 and the north lecture room of 336.
These are public-domain candidates only; no edits to registered GIS or adjacent buildings."""
from approach172 import *
import approach172 as a
from shapely.affinity import rotate
from shapely.geometry import mapping,shape
from collections import defaultdict
from shapely.ops import nearest_points
OVER=DEV/'庭院环境候选'
OVER.mkdir(exist_ok=True)
COURT=PLAN/'楼前铺地实图约束.json'
ALL=read(LEDGER)
DIR={r['part_id'][-6:]:HIGH/r['directory']for r in ALL['parts']if r.get('batch')in ['25','26','27','28','29','30']}
MAIN_R2=DIR['000050']
def source_shapes():
    school=read(DIR['000039']/'contacts_R172.json')
    a39=Polygon(school['shell_outline'])
    p39=[Polygon(school[z])for z in ['west_stair_outline','south_stair_outline']]
    p39.extend(Polygon(o)for o in school['raised_planters'])
    b45,steps45=[shape(j['geometry'])for j in read(DIR['000045']/'建筑与北阶外廓.geojson')['features']]
    bed45=shape(read(DIR['000045']/'附墙花境.geojson')['features'][0]['geometry'])
    ls={f['properties']['kind']:shape(f['geometry'])for f in read(MAIN_R2/'原位有效占地.geojson')['features']}
    eg=sh.union_all([ls['main'],ls['south_link']])
    cores={'000039':a39,'000045':b45,'000050':eg}
    beds={'000039':sh.union_all([a39,*p39],grid_size=.0001),'000045':sh.union_all([b45,steps45,bed45],grid_size=.0001),
            '000050':sh.union_all([q for k,q in ls.items()if k!='eaves'],grid_size=.0001)}
    supplemental=read(HIGH/'补录01/SCX339_一九一五原附小/contacts_R172.json')
    cores['SCX339']=Polygon(supplemental['shell_outline']).union(Polygon(supplemental['B_footprint']))
    beds['SCX339']=sh.union_all([cores['SCX339'],Polygon(supplemental['west_stair_outline']),Polygon(supplemental['south_stair_outline'])],grid_size=.0001)
    if 'next'in sys.argv:
        for j,path in DIR.items():
            if not path.parent.name.endswith('27') or not (path/'contacts_R172.json').exists():continue
            for target in ['原位有效占地.geojson','建筑与入口外廓.geojson','建筑与北阶外廓.geojson','建筑与南阶外廓.geojson','建筑台阶与檐线.geojson']:
                if not (path/target).exists():continue
                features=read(path/target)['features']
                shell=[shape(f['geometry'])for f in features if f['properties'].get('kind')in ('main','outer_contour','primary','wing','wall','appendix','body')]
                footprint=[shape(f['geometry'])for f in features if f['properties'].get('kind')not in ('eaves','eave','roof','cut')]
                if shell and footprint:
                    cores[j]=sh.union_all(shell,grid_size=.0001);beds[j]=sh.union_all(footprint,grid_size=.0001)
                    break
    if '000046' in beds:
        # The raised court is already part of 338, so no grass may grow inside its U-shaped trim.
        yard=Polygon(read(DIR['000046']/'院台外廓与南坡控制.json')['court'])
        beds['000046']=sh.union_all([beds['000046'],yard],grid_size=.00001)
    for k,body in cores.items():
        write(OVER/(k+'.geojson'),dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(code=k,use='building',status='inferred_display_revision'),geometry=mapping(body)),dict(type='Feature',properties=dict(code=k,use='exclusion',status='inferred_display_revision'),geometry=mapping(beds[k]))]))
    return cores,beds
def extra_339():
    # CAD 2021 secondary reference only. Not part of the registered IDs.
    raw=np.array([[855,724],[1071,769],[1050,859],[839,817]],float)
    coord=raw@np.array([[.0784011,.00026713],[.00026713,-.0784011]])+[96.6083,212.6758]
    shape=Polygon(coord)
    write(OVER/'339待核总图框.geojson',dict(type='FeatureCollection',features=[dict(type='Feature',properties=dict(code='REF339',use='reserve',evidence='2021-06-17 road works, unconfirmed approximately 1.84m center RMS'),geometry=mapping(shape))]))
    return shape
def prepare():
    group1,holes1,st1=fetch()
    group2,holes2,st2=fetch('26',only={'000039','000045'})
    assert len(st1)==10 and len(st2)==2 and len([o for o in group1 if o['code']=='000050'])==4
    gr3,cut3,sig3=fetch('SC')
    groups=[*group1,*group2,*gr3];cuts={**holes1,**holes2,**cut3};sigs={**st1,**st2,**sig3}
    cores,beds=source_shapes()
    if 'next'in sys.argv:
        add,cut,sha=fetch('27',only=set(cores))
        groups.extend(add);cuts.update(cut);sigs.update(sha)
    d=read(DIR['000039']/'contacts_R172.json')
    p=sh.union_all([Polygon(d['proposed_hard_area']),Polygon(d['west_walk_margin'])],grid_size=.00004)
    axis=np.asarray(d['shell_outline'])[:2];span=unit(axis[1]-axis[0])
    q39=[r for r in groups if r['code']=='000039']
    footprint=sh.union_all([p,*[q['shape']for q in q39]],grid_size=.00004)
    wells=[]
    frame=np.array([span,[-span[1],span[0]]])
    for src in d['public_tree_candidates']:
        pos=np.asarray(d['active_tree_points'].get(src['near'],src['xy']))[:2]
        tree=src['near'];width=.80 if tree.endswith('19619')else .672
        ring=Polygon(np.array([[-1.,-1.],[1.,-1.],[1.,1.],[-1.,1.]])*width@frame+pos)
        ring=ring.buffer(-.13).buffer(.13,quad_segs=7)
        wells.append(dict(tree=tree,area=ring.area,centre=pos,geometry=mapping(ring),scope='原场既有树位保留，接合范围与树种按同址实景推定。'))
        footprint=footprint.difference(ring)
    last=Point(d['active_tree_points']['R17_CHM_FILL_0561_1197'][:2])
    keep=last.buffer(.54,quad_segs=11);footprint=footprint.difference(keep)
    wells.append(dict(tree='R17_CHM_FILL_0561_1197',area=keep.area,centre=list(last.coords[0]),geometry=mapping(keep),scope='西南口根区'))
    footprint=footprint.difference(beds['000039'].buffer(-.016)).simplify(.001)
    for r in q39:r['shape']=footprint
    info={'000039':dict(axis=axis,holes=wells,source=digest(DIR['000039']/'contacts_R172.json'))}
    cautions=[]
    extras=extra_339()
    orig=read(DEV/'实际建筑与母地形.json')['buildings']
    lots={k:shape(row['shape'])for k,row in orig.items()};lots.update(cores)
    for r in groups:
        k=r['code']
        g=r['shape']
        if k in beds and k!='000039':
            g=g.difference(beds[k].buffer(-.016))
        blockers=[]
        for key,wall in lots.items():
            if (k==key and k not in cores)or g.distance(wall)>.02:continue
            area=g.intersection(wall).area
            if area<.0005:continue
            if k!=key:blockers.append(dict(code=key,area=area))
            g=g.difference(wall.buffer(.012))
        if blockers:cautions.append(dict(t=r['label'],items=blockers))
        if k!='SCX339'and g.distance(extras)<.02:cautions.append(dict(t=r['label'],near='339',a=g.intersection(extras).area))
        r['shape']=g
    return groups,cuts,sigs,info,beds,cautions
def run():
    data,cutlist,sigs,courts,beds,risks=prepare();print('verify',len(sigs),risks,flush=True)
    if 'sketch'in sys.argv:return
    system=au.PublicField()
    if len(MATERIALS)<12:MATERIALS.append('旧蓝灰边带')
    holes(system,cutlist)
    import apron340_172 as graded
    graded.clip340(system)
    graded.bake()
    support=graded.Graded()
    if 'next'in sys.argv:
        import hillside172 as hillside
        hillside.add();hillside.bake_join()
        support=hillside.AllGround()
    report,cache,polys=deploy(data,support,courts)
    mask=masks(data,polys,beds)
    np.savez_compressed(PACK,**cache)
    write(COURT,dict(source_sha=sigs,additional_risk=risks,courts=courts,actual_mask={k:mapping(v)for k,v in beds.items()},
        source_anchors=['340 西南侧与门前树池实景','346 北侧通讯楼历史实景','336 主楼北侧地形与2021校道施工图','马岗顶道路及校图'],status='inferred_only'))
    write(CONTACT,dict(batch='25+26',base=BASE_SHA172,contact_sha=sigs,chambers=digest(CAVITY),panels=digest(PACK),paths=report,
          protection=mask,frontage=digest(COURT),noted='入口、材料与非现行道路宽度试显。校内通行权未推定。真实原位控制数据见每栋登记。'))
    print('generated',len(report),sum(r['metrics']['plates']for r in report.values()),sum(q['metrics']['area_m2']for q in report.values()))
if __name__=='__main__':run()
