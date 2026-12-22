from base18 import *
import csv,shutil,os,hashlib,re,zipfile
from html.parser import HTMLParser
def verify():
 out=read(CHECK/'输入.json')
 assert digest(MAST)==out['master']
 items=[read(CHECK/'重开'/f'{i}.json')for i in range(9)]
 sets=[]
 for t in items:
    assert t['passed'] and t['sha256']==digest(DST/t['file']) and t['root_count']==35037 and t['relocated']==7 and t['resampled_tips']==12
    assert len(t['mapped_by_code'])==115 and min(t['mapped_by_code'].values())>0 and t['libraries']==127 and not t['missing']and not t['unpacked']
    sets.extend(t['regional'])
 assert len(set(sets))==len(sets)==98
 for k,h in out['libraries'].items():assert h==digest(REV/k),k
 for k,h in out['panels'].items():assert h==digest(REV/k),k
 assert digest(TRACK)==out['track']
 assert len(list(DST.rglob('*.blend')))==136
 assert len(list(csv.reader((DST/'建模与材质覆盖.csv').open(encoding='utf-8-sig'))))==297
 coverage=read(CHECK/'逐栋保存验证.json.gz')
 for k,d in coverage.items():
    p=next(a for a in (R18LIB/'实网格'/(k+'.blend'),R18LIB/'新增入图库'/(k+'.blend'))if a.exists())
    assert d['saved']==digest(p)
 checked=read(CHECK/'成品实面交接.json')
 assert all(checked[k]['thin']==0 and checked[k]['absmax_m']<.00010 for k in ['east','west','road'])
 assert all(l[-1]==0 for l in checked['lane_marking'])
 for im in (R18LIB/'扫描').glob('*.jpg'):
    assert digest(im)==digest(E/'扫描'/im.name)
 print('Frozen, library and placement checks OK',flush=True)
def collect():
 dest=DST/'复现'
 for file in E.glob('*.py'):
    if file.stem not in ['diagnose18','checkscan','probe18','integrity18']:shutil.copyfile(file,dest/file.name)
 shutil.copyfile(D/'conflicts.json',dest/'conflicts.json')
 db=read(D/'textures.json')
 write(dest/'textures.json',{r['slug']:{k:db[r['slug']][k]for k in ('dimensions','authors')}for r in read(CHECK/'扫描来源.json')})
 shutil.copyfile(E/'guide.html',dest/'guide.html')
 for p in (E/'扫描').glob('*.json'):shutil.copyfile(p,R18LIB/'扫描'/p.name)
 write(CHECK/'表面着色登记.json.gz',{x.stem:read(x)for x in (D/'surface').glob('*.json')})
 print('collected',flush=True)
def package():
 verify();collect()
 imgs={p.stem for p in VIEWS.glob('*.png')}
 for n in ['合版_校园总览','西球场_复验','英东田径场_复验','中轴_复验','林下_复验','松涛园_复验','图书馆南步道_复验']:
    assert n in imgs,n
    ref=read(VIEWS/(n+'.json'))
    assert digest(VIEWS/(n+'.png'))==(ref.get('image')or ref.get('image_sha'))
    if '复验' in n or n.startswith('合版'):assert digest(TARGET)==(ref.get('input_sha')or ref.get('scene_sha'))
 active=sorted([p for p in DST.rglob('*')if p.is_file()and p.name!='SHA256SUMS.txt'])
 sums={p.relative_to(DST).as_posix():digest(p) for p in active}
 (DST/'SHA256SUMS.txt').write_text(''.join(h+'  '+k+'\n'for k,h in sums.items()),encoding='utf8')
 z=E/'SYSU-R18.zip';temp=D/'SYSU-R18-building.zip'
 with zipfile.ZipFile(temp,'w',allowZip64=True) as a:
    for k in list(sums)+['SHA256SUMS.txt']:
        a.write(DST/k,'SYSU-R18/'+k,compress_type=zipfile.ZIP_STORED if Path(k).suffix in ('.blend','.jpg','.png','.gz','.npz')else zipfile.ZIP_DEFLATED)
 test=E/'工作/独立解压'
 test.mkdir(exist_ok=True)
 with zipfile.ZipFile(temp) as a:
    assert len(a.namelist())==len(sums)+1 and len(set(a.namelist()))==len(a.namelist())
    a.extractall(test)
 for k,v in sums.items():assert digest(test/'SYSU-R18'/k)==v
 assert digest(test/'SYSU-R18/SHA256SUMS.txt')==digest(DST/'SHA256SUMS.txt')
 temp.replace(z)
 (E/'SYSU-R18.zip.sha256').write_text(digest(z)+'  '+z.name+'\n','ascii')
 print('Package',len(active)+1,z.stat().st_size,flush=True)
if __name__=='__main__':
 if 'pack'in sys.argv:package()
 else:verify();collect()
