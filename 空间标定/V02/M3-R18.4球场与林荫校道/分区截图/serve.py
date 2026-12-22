from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
base=Path(__file__).resolve().parent
class Local(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(base),**kw)
 def send_head(self):
    if self.path=='/':self.path='/分区截图.html'
    p=Path(self.translate_path(self.path)).resolve()
    if not p.is_relative_to(base)or not p.is_file()or p.suffix.lower()not in ('.html','.png'):return self.send_error(404)
    self.extensions_map.update({'.html':'text/html;charset=utf-8'})
    return super().send_head()
 def do_POST(self):
    if self.path=='/close':self.send_response(204);self.end_headers();self.server.shutdown()
    else:self.send_error(405)
http=ThreadingHTTPServer(('127.0.0.1',0),Local)
print(http.server_port,flush=True);http.serve_forever()
