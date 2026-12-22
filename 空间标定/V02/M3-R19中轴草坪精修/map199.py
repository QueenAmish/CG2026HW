from views199 import *
import html
def map_scene():
 old=read(NEW/'核对/分区资料与机位.json')
 shots=stations()
 render=[]
 write=render.append
 dark='#173e34';dim='#536960';accent='#9a4529';line='#c2cfc1'
 def box(x,y,w,h,fill,r=0):
    write(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}" rx="{r}"/>')
 def txt(x,y,v,size=19,fill=dark,heavy=False,align='start'):
    write(f'<text x="{x}" y="{y}" fill="{fill}" text-anchor="{align}" font-size="{size}" font-weight="{700 if heavy else 400}">{html.escape(v)}</text>')
 def pt(p):return [404+p[0]*1.9235,495-p[1]*1.9235]
 def poly(pts,fill,stroke='none',width=1,tag='polygon'):
    points=' '.join('%.1f,%.1f'%tuple(pt(p))for p in pts)
    write(f'<{tag} points="{points}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>')
 def dot(x,y,rad,fill,outline='none',opacity=1.):
    write(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{rad:.1f}" stroke="{outline}" stroke-width="1.6" fill="{fill}" opacity="{opacity}"/>')
 def dash(x1,y1,x2,y2,c,w):
    write(f'<path d="M{x1:.2f},{y1:.2f}L{x2:.2f},{y2:.2f}" stroke="{c}" stroke-width="{w}"/>')
 write('<svg xmlns="http://www.w3.org/2000/svg" width="1540" height="1100" viewBox="0 0 1540 1100" font-family="Microsoft YaHei, sans-serif">')
 box(0,0,1540,1100,'#f6f4ec')
 txt(49,68,'中轴草坪　/　树下与墙脚',39,dark,True);txt(1490,63,'中山大学广州校区南校园　　R19.9',21,dim,False,'end')
 dash(50,99,1490,99,line,2)
 box(36,131,957,837,'#eef0e7',9)
 poly(old['area'],'#dde6d5','#a1bca7',2.)
 for u in old['lines']:poly(u,'none','#fffcf6',6,'polyline')
 blocks=[v['shape']['coordinates'][0]for v in ids.values()]
 blocks[list(ids).index(115)]=read(job/'avoid.json')['blocks']['115']
 for b in blocks:poly(b,'#bbad96','#a1947d',1)
 pts=temp('roots')
 for x,y,r,n,idx in pts:
    a,b=pt((x,y))
    dot(a,b,4.8+7*r,'#70976c',opacity=.144)
 for x,y,r,n,idx in pts:
    a,b=pt((x,y));dot(a,b,2.05 if idx<0 else 4.26,'#487a50'if idx<0 else '#0d4b36',opacity=.72)
 for code,s in [(i,q)for i,q in check9('候选点')['sites'].items()]:
    x1,x2,y1,y2,_=s;positions=[xy(code,x,y)for x,y in ((x1,y1),(x1,y2),(x2,y2),(x2,y1))]
    poly(positions,'#ba772f','#ad6833',1.)
 for u in check9('地表分布')['benches']:
    x,y=pt(u);dot(x,y,4.5,'#755d2f','#fff')
 for a in [check9('散水板与脚线')['tops'][:32],check9('散水板与脚线')['tops'][32:]]:
    poly(a,'none','#c34924',3.4,'polyline')
 txt(89,185,'北',19,dark,True,'middle');write('<path fill="#173e34" d="M89 198l-9 34 9-6 9 6z"/>')
 dash(83,919,83+96.175,919,dark,3)
 for i in [83,131.0875,179.175]:dash(i,911,i,919,dark,2)
 txt(130,945,'50 m',16,dim,False,'middle')
 txt(1033,171,'新增低机位',28,dark,True)
 items=[('01','逸仙路 · 榕根与草毡','粗根间的泥土、碎叶、细梗与低芽',(-38,-29)),('02','护养院 · 坡旁地被','路牌前的弧形细叶和林下疏草',(-26,-37)),('03','校医院 · 西北窗下','连片细叶、露土与旧墙脚',(-56,16)),('04','希伦高屋 · 北墙','门廊两翼的浅色散水与旧草丛',(37,-24)),('05','501 · 北门旁','保留原树位，补树下低叶与枯落物',(-49,5)),('06','怀士堂 · 西侧长凳','脚点、凳下和草地的疏密差别',(-54,28)),('07','黑石屋 · 西门','林缘低叶与主通路之间的净空',(42,31)),('08','马丁堂 · 西墙','校道和停车带之间的窄绿地',(35,-33))]
 for j,(k,t,sub,(dx,dy))in enumerate(items):
    r=shots['N'+k];a,b=pt(r['eye']);c,d=pt(r['aim']);q=np.array([c-a,d-b]);q/=np.linalg.norm(q)
    dash(a,b,a+dx,b+dy,accent,1.6)
    dot(a,b,4.5,'#fffbf0',accent);dot(a+dx,b+dy,18,accent,'white')
    txt(a+dx,b+dy+5,k,16,'#ffffff',True,'middle')
    y=231+87*j;dot(1057,y,19,accent);txt(1057,y+6,k,16,'#fff',True,'middle')
    txt(1091,y+4,t,22,dark,True);txt(1091,y+33,sub,17,dim)
 txt(1034,932,'原始建筑投影和道路为方向参考。',16,dim)
 txt(1034,958,'绿地范围与密度以 Blender 场景为准。',16,dim)
 dash(50,989,1490,989,line,2)
 for x,c,t in [(60,'#487a50','模型树木参考点'),(323,'#ba772f','重点补植校对范围'),(600,'#755d2f','长凳'),(762,'#c34924','墙根散水')]:
    dot(x,1028,7,c);txt(x+16,1035,t,18)
 txt(50,1073,'树位和植物种类含推定。标记线连接机位与编号，不表示朝向。场地底图包含 © OpenStreetMap contributors。',16,dim)
 write('</svg>')
 (R9/'生境分布.svg').write_text(''.join(render),'utf8')
if __name__=='__main__':map_scene()
