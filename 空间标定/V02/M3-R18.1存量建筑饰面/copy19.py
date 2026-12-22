from scope19 import *
(DST/'独立复核.py').stat()
for r in (DST/'SHA256SUMS.txt').read_text(encoding='utf8').splitlines():
 sha,k=r.split('  ',1);p=DST/k
 assert p.resolve().is_relative_to(DST)and digest(p)==sha,k
 if k.startswith(('复现/','检查图/'))or k in ('校园导览.html','技术报告.md','打开说明.md','建模与材质覆盖.csv'):continue
 q=OUT19/k
 if not q.exists():
    q.parent.mkdir(exist_ok=True,parents=True)
    shutil.copyfile(p,q)
    assert digest(q)==sha
write(QA19/'版本输入.json',{'master':digest(TARGET),'reference':digest(OLD/'SHA256SUMS.txt'),'share':len(FILES)+5,'source':'R18','before':read(CHECK/'预审.json')['active_parts']})
print('all sources verified',len(list(OUT19.rglob('*.blend'))))
