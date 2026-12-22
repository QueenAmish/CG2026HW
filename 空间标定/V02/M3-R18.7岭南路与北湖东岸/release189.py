from edition189 import *
import collections,json,io,subprocess
from lxml import html as dom
from PIL import Image
def proof():
 papers=[]
 for i,p in enumerate(NEXT):
    r=read(RELEASE/f'复核/重开/{i}.json')
    assert r['passed']and r['revision']=='R18.9' and r['sha256']==digest(p)
    assert r['libraries']==136 and not r['missing'] and not r['unpacked']
    assert r['play']['foot359']==545 and r['play']['supports']==117
    assert r['neighborhood']['000133']['parts']==4168 and r['neighborhood']['000275']['parts']==427
    assert r['neighborhood']['west_data']==11683 and len(r['neighborhood']['internal_caps'])==21
    assert r['play']['step_to_gate']<.03 and r['neighborhood']['peak'][0]<.03
    assert len(r['mapped_by_code'])==115 and r['tank219']==87 and r['components286']==1210
    papers.append(dict(name=p.name,sha=r['sha256'],objects=r['objects'],interior_groups=len(r['interiors']),libs=r['libraries'],checked=True))
 shared=read(TRACE/'只读库.json')
 for k,h in shared.items():assert digest(RELEASE/k)==h,k
 assert len(list(RELEASE.rglob('*.blend')))==145
 route=read(TALK/'巡览脚本复验.json');assert route['restored']and len(route['routes'])==36 and route['script']==digest(RELEASE/'校园巡览.py')
 return dict(edition='R18.9',scenes=papers,frozen_previous_libraries=len(shared),tests={'entry_count':9,'camera_routes':36,'camera_checks':sum(k['tested']for k in route['routes']),'massing_parts':172,'touched_massing':16,'prior_high_detail_parts':115,'additional_display_parts':6,'merged_athletics':3},basis='工程一致性复验。外业精度、通行许可、室内陈设和特定营业时点不在本次保证范围。')
def commit(src,dest):
 assert dest.resolve().is_relative_to(RELEASE.resolve())
 dest.parent.mkdir(exist_ok=True,parents=True)
 if dest.exists():
    if dest.samefile(src)or digest(src)==digest(dest):return
    assert dest.stat().st_nlink==1
 shutil.copyfile(src,dest)
def supplement():
 # The re-opening validator is standalone. Scene assembly source files are local-workstation recipes.
 for k in codes:
    folder=next(SCHOOLS.glob('批次*/'+k+'_*'))
    dst=doc/k
    for fn in ['资料与建模依据.md','evidence.json','主审结论.md','主审回读.json','主审指纹.json','主审联查.json','验收记录.md','单栋交接核验.json','商服入口证据与修订.md','R03快递入口复验.md','制作验收与交接.md','轮廓核对.png']:
        p=folder/fn
        if p.is_file():commit(p,dst/fn)
    # Portable evidence tabs use the model's own views. Third-party photographs stay in the private working directory.
    for q in ['north','south','east','west','wall_site','exterior','roof','section','interior','entry_shop','post_threshold_R03','stair_rail_detail','entry_stair']:
        p=folder/'visual'/(q+'.png')
        if p.is_file():commit(p,dst/'visual'/p.name)
 for fn in ['沿边定植.json','入口几何.json','巡览脚本复验.json','巡览路线.json','实走图册.json','松涛园弧面支承.json','网球场绿带.json','网球地形.json','网球场替换.json','松园路纵横断面.json','英东网球地表.json','园东现状依据.md','白模包校核.json','灯组日夜.json']:
    if (TALK/fn).is_file():commit(TALK/fn,doc/fn)
 for k in range(9):
    for unit in ('商服通行','试验厅场地'):commit(TRACE/(unit+str(k)+'.json'),doc/'总图及分区'/f'{unit}{k}.json')
 for f in ['门外单车.json','沿边定植.json','351公共面接边预演.json','园东路三株.json','园东店面柱间接缝.json','西片树群.json','屋面补件.json','体量屋面内部缝.json','吊灯.json']:
    if(TRACE/f).is_file():commit(TRACE/f,doc/f)
 out=RELEASE/'复现'
 # Only first-party code. No downloaded imagery, accounts or temporary working data.
 for stem in ['sector25','edition26base','views25','cam26','frame26','sector27','survey27','pit27','patch27','ground27','entry27','neighborhood27','inspect275','inspect351','deck27','street27','west27','look27','alleys27','live27','bridge351','eastgrade27','aisle27','counter27','trials27','check27','verifyMarket27','review27','streetrees27','sites28','slope28','pylon28','diagnose28','regrade28','ramps28','surgery28','joints28','sport28','games28','tennis28','court28','meshattach28','wings28','addcollar28','bow28','skirts28','gate359','walk28','testwalk28','verifyplay28','renew28','daytrip28','cam27','streetsview27','spot28','patrol28','lights27','lampqa28','rebuild_lingnan','guide28','present28','edition189','release189']:
    f=W/(stem+'.py');compile(f.read_text('utf8'),str(f),'exec');commit(f,out/f.name)
 for fname in ('inventory28.html','sights28.html'):
    text=(W/fname).read_text('utf8');(out/(fname+'.txt')).write_text(text,'utf8')
 (out/'复现说明.md').write_text("""# 校园组装和检查

打开展示工程与独立复验不需要本目录。重开检查脚本在上一级目录，从交付包内部读取数据。复现目录展示本版本的材质、几何、接地、校道取样与装配算法，按工作站项目相对路径组织，不含私有原照。

复做需要完整工程的基线、上版模型库、批次 28 至 30 的单栋目录、工作站缓存和 Blender 5.2。脚本按本版本工程目录执行。先在另存的工作副本准备源文件，不要直接重写保存好的交付库。系统 Python 负责实网格切分与准备，Blender 负责载入、装配、保存和回读。各版本已修改的库不叠加运行。

1. 读回 R18.8 的校道和地形三角面，按英东南部新楼、园东商铺及西片现场逐处裁接。核心脚本包括 survey27、patch27、eastgrade27、counter27、street27、deck27、alleys27。场地坐标保持原 V01 整体坐标。
2. 春晖园接坡使用已有 353 楼梯和真实公共面，按 slope28、regrade28、ramps28、surgery28 分段处理。松涛园南弧用 skirts28 和 gate359，从原阶底回读为结构支承。
3. 运动场地网格和器材分别由 tennis28 与 games28 生成。分场几何采用颜色、粗糙度、真实支座与实体线网。分区复用同一套室外库。由 meshattach28 合并地形。入口展示由 entry27、walk28 和各机位脚本完成。
4. renew28 汇编独立复核程序。check27 从总图和八个入口分别重开并加测通行。资产自检、几何与偏差记录在复核目录。内容变更后须从保存版重新检查，不应沿用原指纹。
""",'utf8')
def validate_docs():
 refs=[]
 for name in ['南校园实走.html','范围与资料.html']:
    p=RELEASE/name
    d=dom.fromstring(p.read_text('utf8'))
    for link in d.xpath('//@href|//@src'):
        if str(link).startswith(('https:','http:','data:','#')):continue
        f=link.split('#')[0]
        if f:assert (RELEASE/f).exists(),f
 for q in read(TALK/'实走图册.json'):
    for k in ('img','before'):
        if not q[k]:continue
        p=RELEASE/q[k];refs.append(p)
        i=read(p.with_suffix('.json'))
        if i.get('hash_image'):assert i['hash_image']==digest(p)
        with Image.open(p)as im:im.verify()
 for p in (RELEASE/'现场复看').glob('*.png'):
    if p in refs:continue
    match=next((r for r in refs if digest(p)==digest(r)),None)
    old='怀士堂一带' in p.name and any('俯瞰中央草坪' in r.name for r in refs)
    assert match or old,p.name
    for f in (p,p.with_suffix('.json')):
        moved=SR/('样张存档-'+f.name)
        assert f.parent.resolve()==(RELEASE/'现场复看').resolve() and f.stat().st_nlink==1 and moved.resolve().parent==SR.resolve() and not moved.exists()
        f.rename(moved)
 print('gallery',len(refs),'checked',flush=True)
 return len(refs)
def manifest():
 target=RELEASE/'SHA256SUMS.txt'
 files=sorted(q for q in RELEASE.rglob('*')if q.is_file()and q!=target)
 assert not any(p.suffix in {'.blend1','.tmp','.pyc','.mp4','.mp3','.zip','.log'}or '私有取证' in str(p)or 'edition_189_'in p.name for p in files)
 records={p.relative_to(RELEASE).as_posix():digest(p)for p in files}
 target.write_text(''.join(h+'  '+k+'\n'for k,h in records.items()),'utf8')
 out=dict(files=len(files),bytes=sum(f.stat().st_size for f in files),manifest=digest(target),main=digest(MASTER),shared=len(read(TRACE/'只读库.json')))
 print(out,flush=True);write(TALK/'交付指纹.json',out)
def finalize():
 proofdata=proof()
 from present28 import main
 main();description();helptext()
 supplement()
 proofdata['pictures']=validate_docs()
 proofdata['frames']=len(read(TALK/'实走图册.json'))
 proofdata['receipt_time']=datetime.datetime.now().isoformat(timespec='seconds')
 write(doc/'核验摘要.json',proofdata)
 manifest()
if __name__=='__main__':finalize()
