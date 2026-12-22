from scope19 import *
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
import hashlib
def check():
 assert len(list(OUT19.rglob('*.blend')))==137
 source=OLD/'SHA256SUMS.txt'
 for row in source.read_text(encoding='utf8').splitlines():
    expected,name=row.split('  ',1)
    assert digest(OLD/name)==expected,name
 for k in range(9):
    a=read(QA19/'重开'/f'{k}.json')
    assert a['revision']=='R18.1' and a['libraries']==128 and a['passed']and len(a['mapped_by_code'])==115 and not a['missing'] and not a['unpacked']
    assert digest(OUT19/a['file'])==a['sha256']
 assert len({k for p in (QA19/'重开').glob('*.json') for k in read(p)['regional']})==98
 assert digest(OUT19/'装配/新增入图库/SCX339.blend')==digest(OLD/'装配/新增入图库/SCX339.blend')
 src=read(QA19/'实际覆盖.json');assert src['high']==115 and len(src['pane_before_wall'])==25
 assert len(list((VIEW/'建筑对照').glob('*.png')))==30
 for img in (VIEW/'建筑对照').glob('*原版.png'):
    pre=read(img.with_suffix('.json'));new=read(img.with_name(img.name.replace('原版.png','修订.json')))
    assert pre['world']==new['world'] and pre['span']==new['span'] and pre['xy']==new['xy']
    for c,root in [(pre,OLD),(new,OUT19)]:assert digest(root/c['source'])==c['input_sha'],c['source']
 for p in VIEW.rglob('*.png'):
    if p.name=='R18_校园总览.png':assert digest(p)==digest(VIEWS/'合版_校园总览.png');continue
    a=read(p.with_suffix('.json'));assert digest(p)==(a.get('image')or a.get('image_sha')),p
 assert digest(CAMPUS)==read(VIEW/'饰面_校园总览.json')['scene_sha']
 assert len(list((VIEW/'现场').glob('*.png')))==4
 for c in CODES:
    a=read(DATA/'result'/(c+'.json.gz'));assert digest(OUT19/a['path'])==a['result']
    assert digest(OLD/a['path'])==a['source']
 for n in ('校园导览.html','建筑饰面对照.html','建筑材质清单.csv','打开说明.md','技术报告.md','归档核验.py','独立复核.py'):assert (OUT19/n).is_file()
 print('Inputs, all editions and matched viewpoints OK',flush=True)
def collect():
 d=OUT19/'复现';d.mkdir(exist_ok=True)
 for p in list(HOME.glob('*.py'))+[HOME/'compare19.html']:
    if p.name not in ('evidence19.py','release19.py'):shutil.copyfile(p,d/p.name)
 for p in DATA.glob('deck*.json'):shutil.copyfile(p,QA19/p.name)
 raw=[read(p) for p in sorted((DATA/'validation').glob('*.json.gz'))]
 write(QA19/'源库材质回读.json.gz',raw)
 write(QA19/'合版指纹.json',dict(edition='R18.1',source_manifest=digest(OLD/'SHA256SUMS.txt'),catalog=digest(QA19/'扫描清单R181.json'),master=digest(CAMPUS),libraries={p.relative_to(OUT19).as_posix():digest(p)for p in [*(OUT19/'装配').rglob('*.blend'),*(OUT19/'公共设施').rglob('*.blend')]}))
def main():
 check();collect()
 items=sorted(p for p in OUT19.rglob('*') if p.is_file()and p.name!='SHA256SUMS.txt')
 hashes={p.relative_to(OUT19).as_posix():digest(p)for p in items}
 m=OUT19/'SHA256SUMS.txt'
 m.write_text(''.join(v+'  '+k+'\n'for k,v in hashes.items()),encoding='utf8')
 hashes[m.name]=digest(m)
 path=HOME/'SYSU-R18.1.zip'
 temp=DATA/'SYSU-R18.1.partial'
 with ZipFile(temp,'w',allowZip64=True)as z:
    for k in hashes:z.write(OUT19/k,'SYSU-R18.1/'+k,compress_type=ZIP_STORED if Path(k).suffix in ('.jpg','.png','.npz','.gz','.blend')else ZIP_DEFLATED)
 with ZipFile(temp)as z:
    assert len(z.namelist())==len(hashes)==len(set(z.namelist()))
    for k,h in hashes.items():
        with z.open('SYSU-R18.1/'+k)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==h,k
 temp.replace(path)
 sha=digest(path)
 (HOME/'SYSU-R18.1.zip.sha256').write_text(sha+'  '+path.name+'\n',encoding='ascii')
 print(len(hashes),sha,path.stat().st_size)
if __name__=='__main__':main()
