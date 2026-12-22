from land20 import *
def gen():
 ref={}
 for v in VIEW20.glob('*_原场.json'):
    r=read(v);ref[r['tag']]='同一位置与朝向　/　'+str(round(r['lens'],1))+' mm'
 t=(H/'environment.html').read_text(encoding='utf8').replace('/*REF*/{}',json.dumps(ref,ensure_ascii=False))
 (REL/'场地实景对照.html').write_text(t,encoding='utf8')
 old=(OUT19/'校园导览.html').read_text(encoding='utf8')
 raw=next(r for r in old.splitlines()if r.startswith('const d='))
 data=json.loads(raw[8:].rstrip(';'))
 xyz=np.load(QC/'根脚定版.npz')
 data['old']+=data['trees']
 data['trees']=np.round(xyz['xyz'][xyz['kind']>=20,:2],1).tolist()
 checks=list(csv.reader((REL/'道路节点.csv').open(encoding='utf-8-sig')))[1:]
 data['checks']=[[s[0],float(s[1]),float(s[2]),s[4]]for s in checks]
 old=old.replace(raw,'const d='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+';')
 old=old.replace('康乐园 ｜ R18.1','康乐园 ｜ R18.2').replace('　 /　R18.1','　 /　R18.2')
 old=old.replace(CAMPUS.name,MASTER20.name).replace('检查图/饰面_校园总览.png','检查图/环境/R182_校园总览.png').replace('复核/节点复查.csv','道路节点.csv')
 old=old.replace('href="建筑饰面对照.html">新旧对照','href="场地实景对照.html">场地对照</a><a class="pill" href="建筑饰面对照.html">建筑对照')
 old=old.replace('补植乔木','新增乔木').replace('补植树位','本轮补植').replace('原有树位','原有树位').replace('场地实核','校园外景')
 pics=next(x for x in old.splitlines()if x.startswith('for(let [k,t]of'))
 old=old.replace(pics,"for(let [k,t]of [['北门广场_成品','北门 · 两侧树岛及主通道'],['亲新广场_成品','亲新 · 铺面及边侧停留'],['园东湖岸_成品','园东湖 · 临水乔木'],['岭南路_成品','格兰堂 · 路肩与林缘']]){")
 old=old.replace("'检查图/现场/'+k+'.png'","'检查图/环境/'+k+'.png'")
 (REL/'校园导览.html').write_text(old,encoding='utf8')
 old=(OUT19/'建筑饰面对照.html').read_text(encoding='utf8').replace(CAMPUS.name,MASTER20.name).replace('本次只调整饰面','R18.1 只调整饰面').replace('<a href="#sites">校园视角</a>','<a href="场地实景对照.html">场地对照</a><a href="#sites">建筑视角</a>').replace('在校园里看','在校园里看 · R18.1 视图')
 (REL/'建筑饰面对照.html').write_text(old,encoding='utf8')
 src=OUT19/'建筑材质清单.csv';(REL/src.name).write_text(src.read_text(encoding='utf-8-sig').replace(CAMPUS.name,MASTER20.name),encoding='utf-8-sig')
 print('recreated',len(data['trees']),len(data['checks']),len(ref))
if __name__=='__main__':gen()
