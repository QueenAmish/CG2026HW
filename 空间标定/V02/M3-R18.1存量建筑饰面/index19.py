from scope19 import *
def inject():
 data=read(QA19/'按部件.json')
 summary=read(QA19/'实际覆盖.json')
 def js(r):return json.dumps(r,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')
 html=(HOME/'compare19.html').read_text(encoding='utf8').replace('/*MAP*/{}',js(data)).replace('/*SUM*/{}',js(summary))
 (OUT19/'建筑饰面对照.html').write_text(html,encoding='utf8')
 shutil.copyfile(VIEWS/'合版_校园总览.png',VIEW/'R18_校园总览.png')
 t=(OLD/'校园导览.html').read_text('utf8')
 original=next(r for r in t.splitlines()if r.startswith('const d='))
 coords=json.loads(original[8:].rstrip(';'))
 for item in coords['rows']:
    k=item[0]
    if k in data:
        item[3]=data[k]['path'];item[4]=data[k]['after'];item[5]=data[k]['textured']
 t=t.replace(original,'const d='+js(coords)+';')
 t=t.replace(TARGET.name,CAMPUS.name).replace('建模与材质覆盖.csv','建筑材质清单.csv').replace('R18</small>','R18.1</small>').replace('合版_校园总览.png','饰面_校园总览.png')
 t=t.replace('<a class="pill" href="检查图/','<a class="pill" href="建筑饰面对照.html">新旧对照</a><a class="pill" href="检查图/')
 old=next(r for r in t.splitlines() if r.startswith('for(let [k,t]of'))
 t=t.replace(old,"for(let [k,t]of [['逸夫东梯_修订','逸夫文化艺术中心 · 入口'],['生科东入口_修订','生命科学楼 1 号楼 · 砖券'],['中山楼东门_修订','中山楼 · 石拱'],['宿舍窗内_修订','173 栋 · 室内曝光检查']]){")
 t=t.replace("'检查图/'+k+'.png'","'检查图/现场/'+k+'.png'")
 t=t.replace('康乐园 ｜ R18 校园导览','康乐园 ｜ R18.1 校园导览')
 (OUT19/'校园导览.html').write_text(t,encoding='utf8')
 print('entries',len(data),'registered',len(coords['rows']))
if __name__=='__main__':inject()
