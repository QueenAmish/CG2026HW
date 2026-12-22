from base19 import *
import shutil,html,math,zipfile
def render_sections(dest):
 def inset(x,y,lines,title,limits,marked):
    low=min(v[3]for line in lines for v in line);high=max(v[3]for line in lines for v in line);gap=high-low
    z0=low-max(.024,gap*.09);z1=high+max(.024,gap*.13)
    def xy(t,z):return x+100+((t-limits[0])/(limits[1]-limits[0]))*905,y+218-158*(z-z0)/(z1-z0)
    txt=[f'<text x="{x+18}" y="{y+32}" font-size="22" font-weight="600">{title}</text>']
    for j in range(5):
        px,py=xy(limits[0],z0+(z1-z0)*j/4)
        txt.append(f'<path d="M{px} {py}h905" stroke="#dadfd7"/><text x="{px-13}" y="{py+5}" text-anchor="end">{z0+(z1-z0)*j/4:.3f}</text>')
    for j in range(6):
        t=limits[0]+(limits[1]-limits[0])*j/5
        px,py=xy(t,z0);txt.append(f'<text x="{px}" y="{py+23}" text-anchor="middle">{t:.2f}</text>')
    for r,c in zip(lines,['#b36339','#006551']):
        pts=' '.join('%.2f,%.2f'%xy(v[0],v[3])for v in r)
        txt.append(f'<polyline points="{pts}" stroke="{c}" stroke-width="2.6" fill="none"/>')
    if marked:
        for row in lines[0]:
            if row[4]=='soil':
                cx,cy=xy(row[0],row[3]);txt.append(f'<circle cx="{cx}" cy="{cy}" r="6" fill="none" stroke="#b36339" stroke-width="2"/>')
    return ''.join(txt)
 before=read(TMP/'before-sections.json');after=read(TMP/'repair-sections.json')
 sections=[('ting/0',[-6.65,-5.04],'惺亭南阶 · 圆台与上阶相接'),('eastStone/-0.42',[20.90,21.85],'铜像东侧 · 石径与校道接缝'),('east/0',[0.,10.8],'史达理堂 · 东门入口剖面'),('north/0',[15.60,25.5],'中央石径 · 岭南路交口')]
 svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1080 1210" width="1080" height="1210" font-family="Microsoft YaHei, sans-serif" fill="#153a32" font-size="15"><rect width="1080" height="1210" fill="#faf9f4"/><text x="40" y="47" font-size="29" font-weight="600">R19　石径与入口剖面</text><text x="40" y="79">横轴为各测线里程，纵轴为项目显示标高，单位均为米。纵向比例因图而异。</text><text x="40" y="106" fill="#b36339">橙色　修正前　○ 露土位置</text><text x="320" y="106" fill="#006551">绿色　修正后　重合处仅见绿色</text>']
 for j,(k,lim,t)in enumerate(sections):
    groups=[[v for v in b[k]['trace'] if lim[0]<=v[0]<=lim[1]]for b in [before,after]]
    svg.append(inset(22,124+j*267,groups,t,lim,j==1))
 svg.append('</svg>');dest.write_text(''.join(svg),'utf8')
def docs():
 pic=OUT/'复核';pic.mkdir(exist_ok=True)
 render_sections(pic/'交接剖面.svg')
 for src in ['主审回读.json','原位边界.geojson','坐标锁定.json','北侧借景.json','树冠与林缘.json','中轴饰面.json','现场调整.json','草缘抽查.json','before-三线剖面.json','repair-三线剖面.json','边界裁切.json']:
    shutil.copyfile(QA/src,pic/src)
 for src in ['evidence.json','资料与建模依据.md']:shutil.copyfile(D/src,OUT/src)
 for folder,names in [('before_color',['walk','north','pavilion']),('final_color',['wide','walk','north','pavilion']),('before_white',['top','north','hall','entry','pavilion','join']),('repair_white',['pavilion','join'])]:
    for n in names:
        shutil.copyfile(QA/folder/(n+'.png'),pic/(folder+'-'+n+'.png'))
        shutil.copyfile(QA/folder/(n+'.json'),pic/(folder+'-'+n+'.json'))
 roll=read(QA/'主审回读.json')
 assert roll['sha256']==sha(final) and not roll['crossings']and not roll['outside_lights'] and roll['source_unchanged']
 assert not any(c[2]or c[3]for r in roll['tour'] for c in r['checks'])
 assert all(r['checks'][0][5]<.03 for r in roll['tour'])
 out=OUT/'离线审阅.html'
 page=(D/'index.tpl').read_text('utf8')
 tr=''.join(f'<tr><td>{i}</td><td>{o["name"]}</td><td>{o["length"]:.1f} m</td><td>{o["checks"][0][1]:,}</td></tr>' for i,o in enumerate(roll['tour'],1))
 page=page.replace('ROUTE_ROWS',tr)
 for k in ['walk','north','pavilion']:
    a=read(QA/'before_color'/(k+'.json'));b=read(QA/'final_color'/(k+'.json'))
    assert a['lens']==b['lens'] and a['camera']==b['camera']
 out.write_text(page,'utf8')
 files=sorted(p for p in OUT.rglob('*')if p.is_file()and p.name!='SHA256SUMS.txt')
 (OUT/'SHA256SUMS.txt').write_text(''.join(sha(p)+'  '+p.relative_to(OUT).as_posix()+'\n'for p in files),'utf8')
def archive():
 dest=D/'SYSU-Central-Lawn-R19.zip'
 with zipfile.ZipFile(dest,'w',allowZip64=True)as z:
    for p in sorted(OUT.rglob('*')):
        if p.is_file():z.write(p,'中轴草坪R19/'+p.relative_to(OUT).as_posix(),compress_type=zipfile.ZIP_STORED if p.suffix in ('.blend','.png')else zipfile.ZIP_DEFLATED)
 with zipfile.ZipFile(dest)as z:
    for line in (OUT/'SHA256SUMS.txt').read_text('utf8').splitlines():
        h,n=line.split('  ',1)
        with z.open('中轴草坪R19/'+n)as src:assert hashlib.file_digest(src,'sha256').hexdigest()==h,n
    print('archive verified',len(z.namelist()),dest.stat().st_size)
 dest.with_suffix('.zip.sha256').write_text(sha(dest)+'  '+dest.name+'\n','ascii')
if __name__=='__main__':docs();archive()
