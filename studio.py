import dispatch
import quick
import learning
from broadcast import case,run,load,create,document,PROFILES,ROOT,sha
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
import os,json,shutil,subprocess,sys,secrets,threading,webbrowser
from pathlib import Path
jobs=set()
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
        return (None if parts[2]=='start' else case(parts[2])),parts[3]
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
            p,leaf=self.route()
            if p is None:
                if leaf=='index.html':return self.send(ROOT/'quick.html',kind='text/html; charset=utf-8')
                raise ValueError('Unknown page')
            d=load(p/'report.json')
            if leaf=='profiles':return self.send(learning.listings())
            if leaf=='draft.pdf':return self.send(learning.DB/learning.draft(load(p/'learning.json')['id'])['id']/'source.pdf',kind='application/pdf')
            if leaf=='spec.pdf':return self.send(document(d['profile']),kind='application/pdf')
            if leaf=='checks.csv':return self.send(p/leaf,kind='text/csv',attachment=leaf)
            if leaf=='report.json':return self.send(d)
            if leaf=='index.html':return self.send((ROOT/'desk.html').read_text().replace('__DATA__',json.dumps(d).replace('<',r'\u003c')).encode(),kind='text/html; charset=utf-8')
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
            if self.headers.get('Origin')!='http://'+host:raise ValueError('Check origin')
            size=int(self.headers.get('Content-Length',0))
            if p is None:
                if leaf=='sheet':
                    if self.headers.get('Content-Type')!='application/pdf' or not 0<size<=20_000_000:raise ValueError('Select a PDF under 20 MB.')
                    return self.send(quick.read_spec(self.rfile.read(size)))
                if self.headers.get('Content-Type')!='application/json' or not 0<size<5000:raise ValueError('Invalid request')
                req=json.loads(self.rfile.read(size))
                if leaf=='choose':return self.send(quick.choose())
                if leaf=='example':return self.send(quick.example())
                if leaf=='prepare':
                    q=quick.scan(req,agent=True);jobs.add(q.name)
                    return self.send(dispatch.status(q))
                if leaf=='progress':
                    name=req['case']
                    if name not in jobs:raise ValueError('This task is not open in this session.')
                    info=dispatch.status(dispatch.locate(name))
                    if info['report']:allowed.add(name)
                    return self.send(info)
                if leaf=='scan':
                    q=quick.scan(req);allowed.add(q.name);return self.send(dict(case=q.name))
                raise ValueError('Unknown action')
            if leaf=='learn':
                if self.headers.get('Content-Type')!='application/pdf' or not 0<size<=20_000_000:raise ValueError('Choose a PDF up to 20 MB')
                d=learning.learn(self.rfile.read(size))
                (p/'learning.json').write_text(json.dumps(dict(id=d['id'])))
                return self.send(dict(id=d['id'],hits=d['hits'],sha=d['sha'],blank=sum(not page.strip() for page in d['pages'])))
            if self.headers.get('Content-Type')!='application/json' or not 0<size<5000:raise ValueError('Check request')
            req=json.loads(self.rfile.read(size))
            if leaf in ('advice','approve'):
                name=load(p/'learning.json')['id']
                if name!=req['id']:raise ValueError('Draft changed. Reopen the PDF.')
                if leaf=='advice':
                    path=learning.DB/name/'advice.txt'
                    return self.send(dict(text=path.read_text() if path.exists() else ''))
                if req.get('confirmed') is not True:raise ValueError('Confirm the selected rules first')
                return self.send(dict(key=learning.approve(name,req['title'],req['choices'])))
            key=req['profile']
            if key not in PROFILES and key not in learning.listings():raise ValueError('Unknown destination')
            if leaf=='rescan':
                source=Path(load(p/'input.json')['path'])
                if sha(source)!=load(p/'report.json')['before']['sha256']:raise ValueError('Source changed. Open the master again.')
                q=create(key,source);allowed.add(q.name);return self.send(dict(case=q.name))
            if leaf=='patch':
                if (p/'assignment.json').exists():raise ValueError('Agent task. Return to the agent console.')
                if key!=load(p/'report.json')['profile']:raise ValueError('Destination changed. Open a master for this profile first.')
                run(p.name,['patch']);return self.send(load(p/'report.json'))
            if leaf not in ('open','demo'):raise ValueError('Invalid action')
            q=new(key,leaf=='demo');allowed.add(q.name);self.send(dict(case=q.name))
        except Exception as e:self.send(dict(error=str(e)[-450:]),400)
        finally:lock.release()
if __name__=='__main__':
    fragment=''
    p=Path('start')
    if len(sys.argv)==3 and sys.argv[1]=='--recheck':
        old=case(sys.argv[2])
        d=load(old/'report.json')
        src=Path(load(old/'input.json')['path'])
        if sha(src)!=d['before']['sha256']:raise ValueError('Original changed. Start a new check.')
        key=d['profile']
        if key.startswith('custom-') and learning.profile(key)['restricted']:raise ValueError('Reopen the sheet to resolve conflicting rules.')
        pending=dispatch.prepare(key,src,{})
        jobs.add(pending.name)
        fragment='#'+pending.name
    elif len(sys.argv)>1:
        name=sys.argv[1]
        if (ROOT/'runs'/name/'assignment.json').exists():
            dispatch.locate(name)
            jobs.add(name)
            fragment='#'+name
        else:p=case(name)
    allowed.update([p.name,"start"])
    server=ThreadingHTTPServer(('127.0.0.1',0),Desk)
    host='127.0.0.1:'+str(server.server_port)
    url=f'http://{host}/{token}/{p.name}/index.html'+fragment;print(url,flush=True)
    if not os.getenv('HEADLESS'):webbrowser.open(url)
    server.serve_forever()
