from broadcast import case,run,load,create,document,PROFILES,ROOT,sha
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import os,json,shutil,subprocess,sys,secrets,threading,webbrowser
from pathlib import Path
token=secrets.token_hex(24);allowed=set();lock=threading.Lock()
def new(key,demo):
    document(key)
    if demo:
        src=ROOT/subprocess.check_output(['bash','fixture.sh','29.996633'],text=True,cwd=ROOT).strip()
    else:
        src=Path(subprocess.check_output(['zenity','--file-selection','--title=Choose a broadcast master'],text=True).rstrip('\n'))
    return create(key,src)
class Desk(BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def route(self):
        parts=self.path.split('?')[0].split('/')
        if len(parts)!=4 or parts[1]!=token or parts[2] not in allowed or self.headers.get('Host')!=host:raise ValueError('No session')
        return case(parts[2]),parts[3]
    def send(self,data,status=200,kind='application/json',attachment=None):
        file=isinstance(data,Path)
        if not file:data=json.dumps(data).encode() if not isinstance(data,bytes) else data
        self.send_response(status)
        self.send_header('Content-Type',kind)
        self.send_header('Content-Length',str(data.stat().st_size if file else len(data)))
        self.send_header('Cache-Control','no-store')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        if kind.startswith('text/html'):self.send_header('Content-Security-Policy',"default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'")
        if attachment:self.send_header('Content-Disposition','attachment; filename="'+attachment+'"')
        self.end_headers()
        if file:
            with data.open('rb') as f:shutil.copyfileobj(f,self.wfile)
        else:self.wfile.write(data)
    def do_GET(self):
        try:
            p,leaf=self.route();d=load(p/'report.json')
            if leaf=='spec.pdf':return self.send(document(d['profile']),kind='application/pdf')
            if leaf=='checks.csv':return self.send(p/leaf,kind='text/csv',attachment=leaf)
            if leaf=='report.json':return self.send(d)
            if leaf=='index.html':return self.send(p/leaf,kind='text/html; charset=utf-8')
            if leaf=='candidate.mov' and 'after' in d:
                movie=p/d['candidate']
                if sha(movie)!=d['after']['sha256']:raise ValueError('Candidate changed')
                return self.send(movie,kind='video/quicktime',attachment='SPOT.mov')
        except (BrokenPipeError,ConnectionResetError):return
        except (OSError,ValueError):pass
        self.send({},404)
    def do_POST(self):
        if not lock.acquire(False):return self.send({'error':'Busy'},409)
        try:
            p,leaf=self.route()
            if self.headers.get('Origin')!='http://'+host or self.headers.get('Content-Type')!='application/json':raise ValueError('Check origin')
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<100:raise ValueError('Bad request')
            key=json.loads(self.rfile.read(size))['profile']
            if key not in PROFILES:raise ValueError('Unknown destination')
            if leaf=='patch':
                if key!=load(p/'report.json')['profile']:raise ValueError('Destination changed. Open a master for this profile first.')
                run(p.name,['patch']);return self.send(load(p/'report.json'))
            if leaf not in ('open','demo'):raise ValueError('Invalid action')
            q=new(key,leaf=='demo');allowed.add(q.name);self.send(dict(case=q.name))
        except Exception as e:self.send(dict(error=str(e)[-450:]),400)
        finally:lock.release()
if __name__=='__main__':
    p=case(sys.argv[1]) if len(sys.argv)>1 else new('demo',True)
    allowed.add(p.name)
    server=ThreadingHTTPServer(('127.0.0.1',0),Desk)
    host='127.0.0.1:'+str(server.server_port)
    url=f'http://{host}/{token}/{p.name}/index.html';print(url,flush=True)
    if not os.getenv('HEADLESS'):webbrowser.open(url)
    server.serve_forever()
