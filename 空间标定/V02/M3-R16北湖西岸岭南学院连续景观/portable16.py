"""A one-file review gallery with no local path dependencies or photography."""
import base64,json,html,re
from project_r16 import *
from html.parser import HTMLParser
from PIL import Image
class Paths(HTMLParser):
    def __init__(self):
        super().__init__();self.sources=set()
    def handle_starttag(self,tag,attrs):
        for k,v in attrs:
            if k in ("href","src") and v and not v.startswith("#"):self.sources.add(v)
def build():
    page=(ROOT/"打开导览.html").read_text(encoding="utf-8")
    p=Paths();p.feed(page)
    pairs=json.loads(page.split("const p=",1)[1].split(",E=id=>",1)[0])
    assert len(pairs)==7
    for row in pairs:
        p.sources.update(row[3:5])
        with Image.open(ROOT/row[3]) as a,Image.open(ROOT/row[4]) as b:assert abs(a.width/a.height-b.width/b.height)<.005
    for src in p.sources:
        assert not Path(src).is_absolute() and ".." not in Path(src).parts and (ROOT/src).exists(),src
    payload={}
    for n in sorted(p.sources):
        if not n.endswith(".png"):continue
        image=ROOT/n
        with Image.open(image) as v:
            v.verify()
        payload[n]=base64.b64encode(image.read_bytes()).decode('ascii')
    # Same source PNG files as the local page. The keys remain relative for inspection.
    page=page.split('<div class="end line">',1)[0]+'<div class="end">R16　·　便携审图版　/　完整场景、白模和技术记录见交付压缩包。</div></main><script>'+page.split("</main>\n<script>",1)[1]
    page=page.replace('src="预览/','data-view="预览/')
    page=page.replace('<script>const p=',"""<script>
const payload=__FILES__, blobs={};
for(const [file,content] of Object.entries(payload)){
const b=atob(content),u=new Uint8Array(b.length);for(let i=0;i<b.length;i++)u[i]=b.charCodeAt(i);
blobs[file]=URL.createObjectURL(new Blob([u],{type:'image/png'}));}
for(const img of document.querySelectorAll('[data-view]'))img.src=blobs[img.getAttribute('data-view')];
for(const a of document.querySelectorAll('a[href]')){const src=a.getAttribute('href');if(blobs[src])a.href=blobs[src];}
const p=""").replace("__FILES__",json.dumps(payload,ensure_ascii=False))
    page=page.replace("=p[i];E('one').src", "=p[i];x=blobs[x];y=blobs[y];E('one').src")
    assert len(payload)>20 and "__DATA__" not in page and "file:///" not in page
    out=V02/"R16_岭南学院便携导览.html"
    out.write_text(page,encoding="utf-8")
    write(WORK/"离线页检查.json",{"panels":len(pairs),"png_assets":len(payload),"links":len(p.sources),"sha256":digest(out)})
    print(out,len(payload),out.stat().st_size)
if __name__=="__main__":build()
