"""Local intake. Opaque handles keep paths and encoder options out of requests."""
import re,secrets,subprocess
from pathlib import Path
import learning
from profiles import ROOT,PROFILES,DB,document
from broadcast import create,run,load,log

specs={}
masters={}

def register_master(path):
    path=path.resolve(strict=True)
    if not path.is_file() or not path.stat().st_size:
        raise ValueError('Choose a non-empty video file.')
    ticket=secrets.token_hex(16)
    masters[ticket]=path
    return dict(ticket=ticket,name=path.name,size=path.stat().st_size)

def choose():
    proc=subprocess.run(['zenity','--file-selection','--title=Choose your master video'],capture_output=True,text=True)
    if proc.returncode:raise ValueError('No master selected. Choose a local video.')
    return register_master(Path(proc.stdout.rstrip('\n')))

def read_spec(data):
    known=next((key for key,(_,h,_) in PROFILES.items() if h==learning.digest(data)),None)
    if known:
        DB.mkdir(exist_ok=True)
        doc=DB/(known+'.pdf')
        if not doc.exists():
            with doc.open('xb') as stream:stream.write(data)
        document(known)
        meta=dict(known=known,title=PROFILES[known][0],fields={},conflicts={},limited=False)
    else:
        d=learning.learn(data)
        hits=d['hits']
        fields={k:v[0] for k,v in hits.items() if len(v)==1}
        conflicts={k:v for k,v in hits.items() if len(v)>1}
        if 'Program loudness' not in fields:fields.pop('Loudness tolerance',None)
        if not fields:raise ValueError('No unambiguous rules found. Try a searchable PDF or review the document manually.')
        meta=dict(draft=d['id'],fields=fields,conflicts=conflicts,limited=len(fields)!=len(hits) or any(not p.strip() for p in d['pages']))
    ticket=secrets.token_hex(16)
    specs[ticket]=meta
    return dict(meta,ticket=ticket)

def example():
    from demo_spec import training_bytes
    src=ROOT/subprocess.check_output(['bash','fixture.sh','3.003'],text=True,cwd=ROOT).strip()
    return dict(spec=read_spec(training_bytes()),master=register_master(src))

def scan(req,agent=False):
    meta=specs.get(req.get('spec'));src=masters.get(req.get('master'))
    if not src or not meta:raise ValueError('Choose the PDF and master again.')
    if req.get('confirm') is not True:raise ValueError('Confirm the displayed targets first.')
    key=meta.get('known')
    if not key:
        label=re.sub(r'[^\w .()-]',' ',str(req.get('label','')))[:60].strip() or 'Local sheet'
        choices={k:0 for k in meta['fields']}
        d=learning.draft(meta['draft'])
        if any(d['hits'].get(k)!=[item] for k,item in meta['fields'].items()):
            raise ValueError('The proposed rules changed. Select the PDF again.')
        key=learning.approve(meta['draft'],label,choices)
    if agent:
        import dispatch
        return dispatch.prepare(key,src,meta['conflicts'])
    p=create(key,src)
    flag_conflicts(p,meta['conflicts'])
    log(p,'quick_intake',dict(repair_requested=req.get('repair') is True,profile=key))
    if req.get('repair') is True and not meta['limited'] and load(p/'report.json')['can_patch']:
        try:run(p.name,['patch'])
        except Exception:
            if 'failure' not in load(p/'report.json'):raise
    return p

def flag_conflicts(p,conflicts):
    if conflicts:
        from broadcast import publish
        result=load(p/'report.json')
        for field,items in conflicts.items():
            result['before']['rows'].append(dict(check=field,actual='Multiple options',target=' / '.join(x['value'] for x in items),status='REVIEW',page=items[0]['page'],action='Ask the destination which option applies. Compare pages '+', '.join(str(x['page']) for x in items)))
        publish(p,result)
        log(p,'conflicts',conflicts)
