"""Only reviewed revisions can enable a patch. All PDF content is data."""
import hashlib,zipfile,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
DB=ROOT/'private'
from demo_spec import demo_bytes
PROFILES={
'demo':('Studio Test · HD spot',hashlib.sha256(demo_bytes()).hexdigest(),1),
'ine':('INE · TV recommendations 2024','b16686983d586c0a52c89ae46b9502447cd58102767655479e8bb493e42dad21',12),
'azteca':('Azteca · HD v4 · 2013','c8470b5153eb1c09c94c900a24aff05e999fd00c974f0cd7c59d0027b4ab8af8',1),
'televisa':('Televisa · HD stereo','18cffb76fcf97463a3320c19da7e6e66c1835bf6d09a6acc2eb1cf322f5876d4',2),
'rtc':('RTC · Televisa export guide 2016','efb576e07153138f61b2ca136f9f445e3f77e3137b7bf9602edb377ed3c051e0',1)}
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def bind(path):
    DB.mkdir(exist_ok=True)
    def add(name,b):
        h=hashlib.sha256(b).hexdigest()
        key=next((k for k,v in PROFILES.items() if v[1]==h),None)
        if key:
            p=DB/(key+'.pdf');p.write_bytes(b)
            text=subprocess.check_output(['pdftotext','-layout',str(p),'-'],timeout=20).decode()
            (DB/(key+'.txt')).write_text(text)
        return dict(name=name,sha256=h,profile=key or 'unmapped · review only')
    if path.suffix.lower()=='.pdf':return [add(path.name,path.read_bytes())]
    with zipfile.ZipFile(path) as z:
        if sum(i.file_size for i in z.infolist())>100000000:raise ValueError('Archive too large')
        items=[add(i.filename,z.read(i)) for i in z.infolist() if not i.is_dir()]
    (DB/'inventory.json').write_text(json.dumps(items,indent=2))
    return items
def document(key):
    if key.startswith('custom-'):
        from learning import profile
        return DB/profile(key)['id']/'source.pdf'
    if key not in PROFILES:raise ValueError('Unknown destination')
    f=DB/(key+'.pdf')
    if key=='demo' and not f.exists():
        DB.mkdir(exist_ok=True)
        f.write_bytes(demo_bytes())
    if not f.is_file() or sha(f)!=PROFILES[key][1]:raise ValueError('Missing or unverified PDF. Import the reviewed ZIP first.')
    return f
