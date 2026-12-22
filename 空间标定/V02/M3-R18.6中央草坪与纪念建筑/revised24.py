from grass21 import *
import hashlib,re
from zipfile import ZipFile,ZIP_STORED,ZIP_DEFLATED
def verify(p,rev):
 refs=[read(p/('复核/重开/%i.json'%i))for i in range(9)]
 for q in refs:
    assert q['revision']==rev and q['passed'] and q['sha256']==digest(p/q['file']),q['file']
    assert len(q['mapped_by_code'])==115 and q['libraries']==129
    assert not q['missing'] and not q['unpacked'] and q['effective_slots']==72
    assert q['new_plants']==110699 and q['new_road_top_faces']==909586
 assert len({c for q in refs for c in q['regional']})==98
 libraries=sorted([f for folder in ['公共设施','装配']for f in (p/folder).rglob('*.blend')])
 assert len(libraries)==129,len(libraries)
 return {q.relative_to(p).as_posix():digest(q)for q in libraries}
def pack(p,rev):
 group='SYSU-'+rev
 src=p/'SHA256SUMS.txt';out=p.parent/(group+'.zip')
 sums={f.relative_to(p).as_posix():digest(f)for f in sorted(p.rglob('*')) if f.is_file()and f!=src}
 src.write_text(''.join(v+'  '+k+'\n'for k,v in sums.items()),'utf8')
 sums[src.name]=digest(src)
 temp=out.with_suffix('.zip.part')
 if shutil.disk_usage(p).free<sum((p/q).stat().st_size for q in sums)+1450000000:raise RuntimeError('disk reservation')
 with ZipFile(temp,'w',allowZip64=True)as z:
    for k in sums:z.write(p/k,group+'/'+k,compress_type=ZIP_STORED if Path(k).suffix in ('.jpg','.png','.gz','.blend','.npz')else ZIP_DEFLATED)
 with ZipFile(temp)as z:
    assert len(sums)==len(set(z.namelist()))==len(z.namelist())
    for k,expected in sums.items():
        with z.open(group+'/'+k)as f:assert hashlib.file_digest(f,'sha256').hexdigest()==expected,k
 temp.replace(out);sha=digest(out)
 out.with_suffix('.zip.sha256').write_text(sha+'  '+out.name+'\n','ascii')
 print('verified',out.name,out.stat().st_size,len(sums),sha,flush=True)
def prepare():
 from guide21 import assemble,sources
 assemble();sources()
 lib=verify(DIST,'R18.3');changed=[k for k,v in lib.items()if REG['libraries'].get(k)!=v]
 assert len(changed)==3,changed
 write(QC21/'输出场景.json',dict(master=digest(SCENE),libraries=lib,modified=changed,verified=True))
 old=read(QC21/'原版校验.json')
 for name in ('岭南路草缘','J04','J14','北草坪近草','北草坪跨片','马岗院落','45','图书馆林下','园东路树脚','南区路肩'):
    before=read(VIS21/(name+'_原场.json'));after=read(VIS21/(name+'_修订.json'))
    assert np.max(abs(np.array(before['camera'])-after['camera']))<1.e-5 and before['lens']==after['lens']
    assert before['input_sha']==old['master'] and after['input_sha']==digest(SCENE)
    assert after['cut']['ground_sources'] and len(after['cut']['ground_sources'])==2
 for f in VIS21.glob('*.png'):
    m=read(f.with_suffix('.json'));assert digest(f)==(m.get('image')or m.get('image_sha'))
 assert digest(REL/'SHA256SUMS.txt')==old['manifest']
 for line in (REL/'SHA256SUMS.txt').read_text('utf8').splitlines():
    v,k=line.split('  ',1);assert digest(REL/k)==v,k
 folder=DIST/'复现/绿地';folder.mkdir(exist_ok=True,parents=True)
 for f in [*BASE21.glob('*21.py'),BASE21/'green.html']:
    if f.name not in ('checksoil21.py','local21.py'):shutil.copyfile(f,folder/f.name)
 print('checks R183 passed',flush=True)
if __name__=='__main__':
 prepare()
 if 'zip'in sys.argv:pack(DIST,'R18.3')
