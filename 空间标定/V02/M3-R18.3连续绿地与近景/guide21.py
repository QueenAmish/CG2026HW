from grass21 import *
import re
def assemble():
 for p in [*REL.glob('*.html'),*REL.glob('*.csv')]:
    txt=p.read_text('utf8').replace(MASTER20.name,SCENE.name)
    if p.name=='校园导览.html':
        txt=txt.replace('R18.2','R18.3').replace('检查图/环境/R182_校园总览.png','检查图/绿地/R183_校园总览.png').replace('<a class="pill" href="场地实景对照.html">','<a class="pill" href="绿地近景对照.html">绿地近景</a><a class="pill" href="场地实景对照.html">')
    elif p.suffix=='.html':
        txt=txt.replace('<a href="校园导览.html">','<a href="绿地近景对照.html">绿地近景</a><a href="校园导览.html">',1)
        if p.name=='建筑饰面对照.html':txt=txt.replace('<div class="links">','<div class="links"><a href="绿地近景对照.html">绿地近景</a>',1)
    (DIST/p.name).write_text(txt,'utf8')
 text=(BASE21/'green.html').read_text('utf8')
 (DIST/'绿地近景对照.html').write_text(text,encoding='utf8')
 for p in DIST.glob('*.html'):
    txt=p.read_text('utf8')
    assert MASTER20.name not in txt,p
    print(p.name,'新链',txt.count('绿地近景对照.html'))
def sources():
 sources=read(DIST/'复核/环境依据.json')['trees']
 chosen=['LIB-W26','LIB-W21','LIB-E21','AIR-21','AIR-24','AX-AERIAL','AX-GROUND','GARDENER-2016','EAST-HILL','EAST-DORM22','EAST-LAKE26','WEST-WALK21','SURVEY','WOODY','CHM','WC-21','ORTHO']
 obj=dict(scope='R18.2 原有绿地、道路补坡与树岛的地被显示',parent=digest(MASTER20),references=[r for r in sources if r['id']in chosen],basis='沿用场地复核记录。道路与冠群边界见上一版的依据与边界。航拍、叶幕及公开地面照片限定开敞与围合关系。未授权的原图不随包分发。',registered='EPSG:32649 / V01 / EGM2008 display / m',observations=[dict(scope='中轴及图书馆',state='photo_estimated',refs=['AX-GROUND','AX-AERIAL','LIB-W26','LIB-W21'],use='开放草坪的低覆盖轮廓、入口边缘的林下层次，台阶和引道保持通行'),dict(scope='东区及运动区',state='photo_estimated',refs=['AIR-21','AIR-24','EAST-LAKE26'],use='道路、林荫与开敞水岸的相对分布'),dict(scope='微观植被',state='inferred',use='R16.2 的 J04、J14、45 作为美术及取景参照。树根距离、林冠、贴路、湿度、养护强度驱动密度。小草种属与逐株位置无实测，林下弓叶为形态补全。'),dict(scope='草地边缘与裸土',state='inferred',use='四套异地表面扫描用于材质，生境场负责混合。没有把扫描图当作校园的测量。')])
 write(QC21/'evidence.json',obj)
if __name__=='__main__':assemble();sources()
