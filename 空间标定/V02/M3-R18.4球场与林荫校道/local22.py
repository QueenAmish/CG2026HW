from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote,urlsplit
import sys
root=Path(__file__).resolve().parent/'交付'
class Reader(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw):super().__init__(*a,directory=str(root),**kw)
 def send_head(self):
    if self.path=='/':self.path='/球场与校道对照.html'
    p=Path(self.translate_path(self.path)).resolve()
    if not p.is_relative_to(root)or not p.is_file()or p.suffix.lower()not in ('.html','.png','.md','.json','.csv'):
        return self.send_error(404)
    return super().send_head()
 def do_POST(self):
    if self.path=='/close':
        self.send_response(204);self.end_headers();self.server.shutdown()
    else:self.send_error(405)
host=ThreadingHTTPServer(('127.0.0.1',0),Reader)
print(host.server_port,flush=True)
host.serve_forever()
