from catalog192 import *
import zipfile,shutil,re
views=[
('东侧校道','eNorth','从怀士堂沿东道向北','横枝伸向道路，原始树位与补植有区分。对照老榕的枝下通行和灰色窄铺带。','v191cmp'),
('东侧校道','eSouth','东道反向望怀士堂','保留广场肩部的开口。石边、主铺与窄铺沿原网格变坡，南端仍有选区裁断。','v191cmp'),
('东侧校道','stoneCorner','东侧板根与路缘','同机位检查主干收腰、板根和路缘交接。左图为本轮粗枝修整前，右图为收尾。','v192'),
('东侧校道','eCrown','从林下看横枝','低叉古树和高干背景树之间形成冠下空间。树干形状为近似。','v191cmp'),
('惺亭与花坛','overhead','中轴的道路关系','北向顶视。花坛与横道按航空影像和两侧旧路口配准。',''),
('惺亭与花坛','round','中央花坛与左右绕行','花坛为两层绿篱，石铺按原地形逐块承托。',''),
('惺亭与花坛','median','从第一道横路看向花坛','低篱肩部增加错落梢叶，压低中心一层植丛。',''),
('惺亭与花坛','walk','旧直路与新花坛','同一位置向北看。花坛取代旧直路，漫游分别从左右绕过。','final'),
('惺亭与花坛','xingSide','林下斜看亭侧','环道从侧面接近亭台。保留栏杆，南北两端上台。','v191cmp'),
('铜像','photo','石径望铜像正面','铜像北面、两侧石级和双旗杆。','final'),
('铜像','statSide','从西侧看铜像石阶','石台两侧短道与校道相接。','v191cmp'),
('铜像','statBack','向北看铜像背面和惺亭','比较树间负空间、近处主干分叉和远处亭子的位置。','v191cmp'),
('西侧院落','westLawn','史达理堂北门石径','从北侧草地向南。石径从楼前横道通到北侧横路，路边草层按距离收低。','v191cmp'),
('西侧院落','westHall','十友堂北庭','依据近期照片保留花墙、苏铁和低龄树列。','v191cmp'),
('怀士堂','facade','怀士堂北面与草坪','怀士堂两肩树和前坪，校庆临时布置不作为常设设施。','v191b'),
('东侧红楼','redCorner','马丁堂西南角','楼角与树下收口。作为区域参照，这一轮未重做建筑本体。','v191cmp'),
('全区','wide','中轴草坪工作区','核心 300 米见方，保留跨界建筑与支承地表。北侧借景只在步行模式启用。','')]
def frame(which,angle):
 for v in which:
    path=QA/(v+'_color')/(angle+'.png')
    if path.is_file()and path.with_suffix('.json').is_file():return path
 raise FileNotFoundError(angle)
def item(k):return frame(['v192latest','v192done'],k)
def feedback(pref):
 rows=[]
 for sector,k,title,msg,v in views:
    q=item(k);p=None
    if v:p=frame([v],k)
    if p:
        old=read(p.with_suffix('.json'));cur=read(q.with_suffix('.json'))
        assert old['camera']==cur['camera'] and old['lens']==cur['lens'],k
    stage='R19.2 · 东道收尾前取景' if 'v192done' in q.parent.name else 'R19.2 · 保存版取景'
    rows.append(dict(title=title,comment=msg,zone=sector,right='取景/'+k+'.png',left=('取景/'+k+'-原.png')if p else '',caption=stage,label=('R19.1' if v.startswith('v191')else 'R19.2 · 第一轮'if v=='v192'else 'R19 初版'),hint='同位置、同焦距。采样和分辨率可能有差异。' if p else '模型取景，非现实照片。'))
    if pref:
        for f,dst in [(q,k),(p,k+'-原')]:
            if f:
                for ext in ['.png','.json']:shutil.copyfile(f.with_suffix(ext),new/'取景'/(dst+ext))
 return rows
def plan():
 import math
 paths=read(TMP/'R192/routes192.json');v=read(D/'evidence.json')
 def xy(a):return [[round(x,2),round(y,2)]for x,y,*_ in a]
 shapes=[xy(r['shape']['coordinates'][0])for r in v['parts']if int(r['id'][-3:])in (3,4,5,14,43,67,80,91,96,98,115,129,139)]
 m={}
 for _,k,*_ in views:
    if k in ('overhead','wide'):continue
    q=read(item(k).with_suffix('.json'))['camera']
    m[k]=[round(q[0][3],2),round(q[1][3],2),round(math.degrees(math.atan2(q[1][2],-q[0][2])),1)]
 return dict(views=m,buildings=shapes,lines=[xy(r['pts'][::7]+[r['pts'][-1]])for r in paths],labels=[[68,91,'惺亭'],[52,5,'铜像'],[28,-149,'怀士堂'],[7,70,'史达理堂'],[-68,86,'十友堂'],[119,29,'马丁堂'],[175,10,'格兰堂'],[44,-52,'中央草坪'],[-63,-163,'↑ 北']])
def web(out,rows,title,desc,foot):
 html=(D/'atlas192.tpl').read_text('utf8').replace('PLAN_DATA',json.dumps(plan(),ensure_ascii=False,separators=(',',':')))
 with (new/'漫游路线.csv').open(encoding='utf-8-sig')as f:
    routes=list(csv.reader(f))[1:]
 html=html.replace('HEAD_LABEL',title).replace('SUB_LABEL',desc).replace('FOOT_LABEL',foot)
 html=html.replace('TABLE_ROWS',''.join(f'<tr><td>{r[0]}</td><td>{r[1]} m</td></tr>'for r in routes))
 html=html.replace('JSON_ROWS',json.dumps(rows,ensure_ascii=False).replace('</','<\\/'))
 out.write_text(html,'utf8')
def atlas(rs):
 out=D/'私有取证/中轴多角度实景对照.html'
 def rel(v):return quote(Path(os.path.relpath(v,out.parent)).as_posix())
 page=[]
 for row in rs:
    n=row['frame'];key=row['code']
    src=rel(row['local']);framepath=rel(new/'取景'/(n+'.png'))if n else ''
    page.append(dict(title=row['angle'],zone=row['zone'],left=src if n else '',right=framepath or src,caption='R19.2 · 对应区域参考机位' if n else '实景资料 · 只核方向，不作镜头配准',label='实景 · '+row['date'],comment=row['judgment'],hint=row['scope']+' · '+key+' · '+row['date'],url=row['source']))
 web(out,page,'实景与模型对读','37 张不同照片，分为六个地点组。先看地标与方向，再看枝下空间和道路边界。照片与模型视角近似，旧照片只按标注用途参考。方向键切换，点图放大。','仅供工作机核对。原始照片仍在各自取证目录，版权归各来源方。')
def build():
 T.mkdir(exist_ok=True,parents=True);(new/'取景').mkdir(exist_ok=True)
 rs=export()
 report=read(g/'独立回读.json');model=next(new.glob('*.blend'))
 assert report['passed']and sha(model)==report['saved'] and report['source_05']
 scope=read(g/'根脚环测.json')
 assert len(scope)==37 and not any(i['missing']for i in scope)
 for file in g.glob('*.json'):
    if file.name=='花坛与绿篱.json' or file.stat().st_size<500000:shutil.copyfile(file,T/file.name)
 for f in ['坐标锁定.json','原位边界.geojson','191实景树位.json']:shutil.copyfile(QA/f,T/f)
 for name in ('overhead','round','eNorth','eSouth'):shutil.copyfile(QA/'v192white_white'/(name+'.png'),T/('白模-'+name+'.png'))
 rep=new/'复现脚本';rep.mkdir(exist_ok=True)
 for n in ['base19','probe19','shoot191','sites191','finish19','clip19','visual19','views192','verify19','survey192','layout192','work192','western192','support192','grounds192','paths19','avenue192','hedge192','lane192','assemble192','collars192','forks192','refine192','fair192','settle192','verify192','verifying192']:
    shutil.copyfile(D/(n+'.py'),rep/(n+'.py'))
 (rep/'制作顺序.md').write_text('''# R19.2 制作入口

已保存工程不依赖本目录。不在解压目录内原位重跑。重新制作需要 V02 工作区的 R19.1、原位取证与工作缓存、R18.6 的预审三角面、R18.9 装配数据和 R16.2 树木构件工具。将本目录脚本置于原来 M3-R19中轴草坪精修 工作区的独立副本中。已有交付文件应另存，生成入口会保存同名新版本。

1. Blender 5.2.3 LTS 后台运行 survey192.py。用带有 NumPy、SciPy 和 Shapely 的普通 Python 执行 layout192.py。
2. Blender 顺序执行 work192.py、support192.py，普通 Python 运行 western192.py，Blender 再执行 grounds192.py 复核白模，检查九条路线。
3. Blender 运行 assemble192.py、collars192.py、forks192.py、refine192.py。普通 Python 执行 fair192.py，再用 Blender 运行 settle192.py。
4. Blender 后台分别执行 verify192.py 和 verifying192.py。不要与其他大型渲染进程并发。复拍例子为 blender -b --factory-startup --disable-autoexec -t 10 --python-exit-code 1 -P views192.py -- color v192latest 960 8 eNorth eSouth stoneCorner eCrown。
''','utf8')
 shutil.copyfile(D/'open192.md',new/'打开说明.md')
 shutil.copyfile(D/'survey_notes192.md',new/'资料与建模依据.md')
 cards=feedback(True);atlas(rs)
 web(new/'离线审阅.html',cards,'沿着大草坪走一圈','从东道出发，沿铜像、花坛和惺亭进入两侧院落。选择位置或用方向键切换，点图放大。','<a href="打开说明.md">使用与取证说明</a>　<a href="照片索引.csv">37 张实景出处</a>　<a href="核对/独立回读.json">保存版复验</a>　<a href="SHA256SUMS.txt">文件校验</a>')
 files=sorted(p for p in new.rglob('*')if p.is_file()and p.name!='SHA256SUMS.txt')
 (new/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(new).as_posix()+'\n'for p in files),'utf8')
 print('collected',len(cards),len(files)+1,sum(p.stat().st_size for p in files))
if __name__=='__main__':build()
