from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit,unquote
root=Path(__file__).resolve().parent
raw=root.parent/'M4-南校园三分钟宣传片/表演/英东/本机/英东资料'
images=sorted([p for p in raw.iterdir()if p.suffix.lower()in ('.jpg','.png')])
images+=[root/'工作/nfd-03.jpg',root/'工作/nfd-11.jpg',root/'工作/xinhua-02.jpg',root.parent/'全校高精度白模/批次01/000129_怀士堂/开放原图/02_2016北面.jpg']
class Server(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def do_GET(self):
    p=unquote(urlsplit(self.path).path)
    if p.startswith('/asset/'):
        try:img=images[int(p.split('/')[-1])]
        except Exception:return self.send_error(404)
        data=img.read_bytes();mime='image/jpeg'if img.suffix=='.jpg'else 'image/png'
    elif p.startswith('/desk'):
        show=range(len(images))if p=='/desk'else [int(t)for t in p[5:].split(',')]
        cols=5 if p=='/desk'else 1
        data=('<!doctype html><meta charset="utf-8"><link rel="icon" href="data:,"><style>body{display:grid;grid-template-columns:repeat('+str(cols)+',1fr);gap:6px}img{display:block;width:100%;height:'+('179px' if cols==5 else 'auto')+';object-fit:contain}</style>'+''.join(f'<div>{i} {images[i].name}<img src="/asset/{i}"></div>' for i in show)).encode();mime='text/html;charset=utf-8'
    else:
        path=Path(self.translate_path(self.path)).resolve()
        if path.is_relative_to(root) and path.is_file() and path.suffix.lower() in ('.html','.png','.json','.md') and not path.is_relative_to(root/'工作'):return super().do_GET()
        return self.send_error(404)
    self.send_response(200); self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_POST(self):
    if self.path!='/close':return self.send_error(403)
    self.send_response(204);self.end_headers();s.shutdown()
s=ThreadingHTTPServer(('127.0.0.1',0),Server)
print(s.server_port,flush=True);s.serve_forever()
