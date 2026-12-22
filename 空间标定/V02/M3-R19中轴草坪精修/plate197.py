from publish197 import *
def objects():
 logs=load197('独立构件');assert logs['source']==load197('交付统计')['sha']
 h="""<!doctype html><meta charset="utf-8">
 <style>
 *{box-sizing:border-box}
 body{margin:0;padding:50px 62px 26px;background:#f4f2e9;color:#1c4136;font:24px/1.48 'Microsoft YaHei',sans-serif}
 header,footer,section{display:flex;gap:18px;align-items:center;justify-content:space-between}
 header{border-bottom:2px solid #91a59a;padding-bottom:22px;margin-bottom:24px}
 h1{font:700 48px SimSun;margin:0;letter-spacing:.04em}
 header b{display:block;font:600 17px Consolas;letter-spacing:.22em;margin-bottom:11px;color:#9b4c32}
 section{align-items:start}figure{margin:0 0 25px;width:49%}
 img{display:block;width:100%;background:radial-gradient(#e4e9e0,#d8e1d8);border-radius:4px}
 figcaption{padding-top:9px}em{font:600 24px Consolas;color:#984b31;margin-right:.9em}
 small{font-size:18px;color:#50675f;margin-left:1.1em}
 footer{font-size:17px;color:#436758;border-top:1px solid #a7baa9;padding-top:16px}
 </style><header><div><b>KANGLE GARDEN　 /　 R19.7</b><h1>校园日常　·　构件近看</h1></div><div>中山大学广州校区南校园</div></header>"""
 subjects=[('A01','榕树下的电动车','后座头盔与带扣'),('B01','501 北门的电动车','绑带、灯罩和线束'),('M03','马丁堂西墙','水平上管与后货架'),('M04','马丁堂西墙','低跨车架与前篮'),('H10','门诊部绿篷','交叉斜撑与伸缩柱'),('H11','棚下咨询桌','钢管折撑与记录夹'),('R01','图书馆西侧','书册、手袋与随行杯'),('R02','黑石屋北径','软檐帽和弯柄伞')]
 for i,(key,title,what) in enumerate(subjects):
    path=shots197/'构件'/(key+'.png')
    assert sha(path)==next(v['sha']for v in logs['shots']if v['item']==key)
    if i%2==0:h+='<section>'
    h+=f'<figure><a href="{path.as_uri()}"><img src="{path.as_uri()}"></a><figcaption><em>{key}</em><strong>{title}</strong><small>{what}</small></figcaption></figure>'
    if i%2:h+='</section>'
 h+='<footer><span>均由 R19.7 保存网格单独取景，采用中性棚光。各格独立构图，物件大小不可互相比量。</span><span>图中随身用品为情境推定</span></footer>'
 page=tmp197/'plate.html';page.write_text(h,'utf8')
 with sync_playwright()as pp:
    exe=next((Path.home()/'AppData/Local/ms-playwright').glob('chromium_headless_shell-*/chrome-headless-shell-win64/chrome-headless-shell.exe'))
    b=pp.chromium.launch(headless=True,executable_path=str(exe));p=b.new_page(viewport={'width':1540,'height':890})
    p.goto(page.as_uri());p.wait_for_function('Array.from(document.images).every(x=>x.naturalWidth>0)')
    p.screenshot(path=str(root197/'构件近看.png'),full_page=True);b.close()
if __name__=='__main__':objects()
