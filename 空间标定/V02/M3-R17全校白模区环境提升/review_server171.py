"""Temporary local browser proof of the inline campus navigator and its review stills only."""
from phase171 import *
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlsplit,unquote
import time
class Review(BaseHTTPRequestHandler):
    def do_GET(self):
        path=unquote(urlsplit(self.path).path)
        f=REV/'南校园实景复核导航.html' if path=='/'else (REV/'地面视角对照.html' if path=='/compare' else (REV/path.lstrip('/')).resolve())
        if f.name=='favicon.ico':
            self.send_response(204);self.end_headers();return
        if (f.is_file()and(f in (REV/'南校园实景复核导航.html',REV/'地面视角对照.html')or(f.is_relative_to(STATIC)and f.suffix in ('.png','.jpg')))):
            body=f.read_bytes()
            self.send_response(200);self.send_header('Content-Type',{'html':'text/html; charset=utf-8','png':'image/png','jpg':'image/jpeg'}[f.suffix[1:]])
            self.send_header('Content-Length',str(len(body)));self.send_header('Cache-Control','no-store');self.end_headers();self.wfile.write(body)
        else:self.send_error(404)
with ThreadingHTTPServer(('127.0.0.1',0),Review)as server:
    print('http://127.0.0.1:%d/'%server.server_address[1],flush=True)
    server.timeout=.4
    end=time.monotonic()+1250
    flag=TEMP/('tmp-pw-stop-'+str(server.server_address[1]))
    while not flag.exists()and time.monotonic()<end:server.handle_request()
