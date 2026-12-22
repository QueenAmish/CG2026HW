from sector25 import *
import requests,hashlib,shutil,subprocess
url='https://graduate.sysu.edu.cn/sites/default/files/2019-01/%E5%8D%97%E6%A0%A1%E5%9B%AD%E9%BB%84%E4%BC%A0%E7%BB%8F%E5%A0%82%EF%BC%88%E9%BB%84%E9%93%AD%E8%A1%8D%E5%A0%82%E3%80%81%E6%9E%97%E6%8A%A4%E5%A0%82%EF%BC%89%E8%80%83%E5%9C%BA%E5%88%86%E5%B8%83%E5%9B%BE.pdf'
pdf=REF/'岭南学院分层.pdf'
if not pdf.exists():
 res=requests.get(url,timeout=35)
 print(res.status_code,len(res.content),res.content[:9])
 if res.content.startswith(b'%PDF'):pdf.write_bytes(res.content)
if pdf.exists():
 write(REPORT/'分层图出处.json',dict(sha=digest(pdf),url=url))
 if shutil.which('pdftoppm'):
    subprocess.run(['pdftoppm','-scale-to','915','-png',str(pdf),str(REF/'plans')],check=True)
 else:
    import fitz
    doc=fitz.open(pdf)
    for i,page in enumerate(doc):page.get_pixmap(matrix=fitz.Matrix(1.1,1.1)).save(REF/('plans-%d.png'%(i+1)))
