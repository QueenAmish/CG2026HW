"""Seal the model checks and create an offline review copy with only redistributable references."""
from context196 import *
from album196 import content,renderpage
from zipfile import ZipFile,ZIP_DEFLATED,ZIP_STORED
from hashlib import sha256
from pathlib import PurePosixPath
import shutil,json
def finish():
    sig=sha(target196)
    assert sha(prior195)==parentSig and sig=='4abb18ff1d48ecc0bce950f8c70669d9c7524797bc2ddbb3443bb75e6bbcbff6'
    for code in ('总图独立回读','最终相机核验','室内漫游核验','窗洞内外及接校道复测','启动面板联测','阅览页测试'):
        assert readback(code)['sha']==sig,code
    cams=readback('最终相机核验');panel=readback('启动面板联测')
    assert cams['collections']=={'核对 · 14区 96机位':96} and not cams['old_labels']
    assert len(panel['routes'])==29 and panel['views']==96 and panel['original_camera_restored']
    assert all(not r['bad']for r in readback('坡道实面抽查'))
    assert readback('阅览页测试')['passed']
    data=content();page=renderpage(data,True)
    assert (root196/'多向实景对照.html').read_text('utf8')==renderpage(data) and '私有取证' not in page
    refs=data['refs'];rows=data['rows']
    assert len(rows)==21 and len(set(r['id'] for r in rows))==21
    allowed=[r['file'] for r in refs.values()if not r.get('private')]
    for r in refs.values():
        if not r.get('private'):assert sha(root196/r['file'])==r['sha256']
    white=D/'SYSU-R19.6-五栋单体.zip';assert sha(white)=='2836088acae09723931f54c72180ac9909def7125fccd9e9688ce811efefb772'
    with ZipFile(white)as a:
        assert a.testzip() is None
        checked={t['id']:t['sha']for t in readback('单栋集成')}
        mains={};prior=[]
        for k in a.namelist():
            if not k.endswith('/model.blend'):continue
            p=PurePosixPath(k)
            if p.parent.name=='原位输入':
                prior.append(int(p.parent.parent.name[:6]))
                continue
            part=int(p.parent.name[:6])
            assert p.parent.parent.name=='批次32' and part not in mains
            mains[part]=sha256(a.read(k)).hexdigest()
        count=len(mains)
        assert count==5 and mains==checked and sorted(prior)==[89,91]
    dest=root196/'复现脚本';dest.mkdir(exist_ok=True)
    for f in [*D.glob('*196.py'),D/'atlas196.tpl',D/'复现流程196.md']:
        if f.suffix=='.py':compile(f.read_text('utf8'),str(f),'exec')
        shutil.copy2(f,dest/f.name)
    journal('交付索引',dict(scene=target196.name,sha256=sig,base=parentSig,labels=cams['collections'],routes=29,region_views=21,
        image_credits='图源与许可.md',photos=len(allowed),source_references=len(refs),individual_zip=white.name,models=count,models_sha256=sha(white)))
    chk=root196/'SHA256SUMS.txt'
    files={p.relative_to(root196).as_posix():(sig if p==target196 else sha(p))for p in sorted(root196.rglob('*'))if p.is_file()and p!=chk}
    chk.write_text(''.join(v+'  '+k+'\n'for k,v in files.items()),'utf8')
    bundle=D/'SYSU-R19.6-多向影像.zip';tmp=bundle.with_suffix('.tmp.zip')
    names=allowed+['方位机位.csv','漫游路线.csv','核验与说明.md','图源与许可.md','实景与修订.png','六处前后.png']
    for v in rows:
        names.extend([v['before'],v['after'],v['light'],v['before'][:-4]+'.json',v['after'][:-4]+'.json'])
    names.extend(x for x in files if x.startswith('核验/')and x.endswith('.json'))
    assert len(set(names))==len(names)
    with ZipFile(tmp,'w',ZIP_DEFLATED)as z:
        z.writestr('多向实景对照.html',page)
        for k in names:
            assert '..'not in PurePosixPath(k).parts and k in files and not PurePosixPath(k).is_absolute()
            if k=='核验/方位与原照.json':
                clean={i:dict(v,file='') if v.get('private')else v for i,v in refs.items()}
                z.writestr(k,json.dumps(clean,ensure_ascii=False,indent=2))
            else:z.write(root196/k,k,ZIP_STORED if k.endswith(('.png','.jpg'))else ZIP_DEFLATED)
    with ZipFile(tmp)as z:
        assert z.testzip()is None and z.read('多向实景对照.html').decode('utf8')==page
        for k in names:
            payload=z.read(k)
            if k!='核验/方位与原照.json':assert sha256(payload).hexdigest()==files[k]
            else:assert json.loads(payload)==clean
            if k.endswith(('.json','.md','.csv')):assert '私有取证/多向196' not in payload.decode('utf8'),k
    if bundle.exists():assert bundle.is_file() and not bundle.is_symlink()and bundle.stat().st_nlink==1
    tmp.replace(bundle)
    print('OK',len(files),'local entries,',len(names)+1,'archive members',bundle.stat().st_size,sha(bundle))
if __name__=='__main__':finish()
