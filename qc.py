import subprocess,json,re,math
from fractions import Fraction
from profiles import PROFILES,sha
RATE=Fraction(30000,1001)
def cmd(args):
    return subprocess.check_output(args,stderr=subprocess.STDOUT,text=True)
def probe(path):
    return json.loads(cmd(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(path)]))
def audio_meter(path,tracks):
    if not tracks:return {}
    prefix=['ffmpeg','-hide_banner','-nostats','-nostdin','-i',str(path)]
    if len(tracks)==16 and all(t['channels']==1 for t in tracks):
        chain='[0:a:0][0:a:1]join=inputs=2:channel_layout=stereo:map=0.0-FL|1.0-FR,'
    elif len(tracks)==1 and tracks[0]['channels']==2:chain='[0:a:0]'
    else:return {}
    log=cmd(prefix+['-filter_complex',chain+'ebur128=peak=true[m]','-map','[m]','-f','null','-'])
    s=log.split('Summary:')[-1]
    i=re.search(r'I:\s+(-?[\d.]+) LUFS',s);p=re.search(r'Peak:\s+(-?[\d.]+)',s)
    if not i or not p or float(i[1])<=-70:return {}
    meter={'integrated':float(i[1]),'peak':float(p[1])}
    for k in ['M','S']:
        vals=[(float(t),float(v)) for t,v in re.findall(r't:\s*([\d.]+).*?\b'+k+r':\s*(-?[\d.]+)',log) if float(t)>=(.399 if k=='M' else 2.999)]
        bad=[(round(t,3),v) for t,v in vals if not -26<=v<=-22]
        meter[k]=dict(count=len(vals),outside=len(bad),first=bad[:5])
    return meter
def routing(path):
    args=['ffmpeg','-v','error','-nostdin','-i',str(path),'-map','0:a','-c:a','pcm_s24le','-f','streamhash','-hash','sha256','-']
    hashes=re.findall(r'SHA256=([0-9a-f]+)',cmd(args))
    if len(hashes)!=16:raise ValueError('Incomplete audio hash set')
    silent=[]
    for k in range(16):
        info=cmd(['ffmpeg','-nostdin','-nostats','-hide_banner','-i',str(path),'-map',f'0:a:{k}','-af','astats=reset=0','-f','null','-'])
        if 'Peak level dB: -inf' in info:silent.append(k+1)
    return hashes,silent
def check(path,key,seconds=None):
    p=probe(path);vlist=[t for t in p['streams'] if t['codec_type']=='video']
    audio=[t for t in p['streams'] if t['codec_type']=='audio']
    if len(vlist)!=1:raise ValueError('Requires exactly one video stream')
    v=vlist[0];az=key=='azteca';ine=key in ('ine','demo');tv=key=='televisa';rtc=key=='rtc'
    if key.startswith('custom-'):
        from learning import inspect_custom
        return inspect_custom(path,key,p,v,audio)
    page=PROFILES[key][2];rows=[]
    def row(label,actual,target,ok=None,ref=page,action='Review with production'):
        rows.append(dict(check=label,actual=str(actual),target=target,status='REVIEW' if ok is None else ('PASS' if ok else 'FAIL'),page=1 if key=='demo' else ref,action='Keep' if ok else action))
    mov=p['format'].get('tags',{}).get('major_brand','').strip()=='qt'
    mxf=p['format']['format_name']=='mxf'
    row('Wrapper', 'QuickTime' if mov else p['format'].get('tags',{}).get('major_brand',p['format']['format_name']), 'MXF or MOV' if az else 'QuickTime MOV',mov or (az and mxf),action='Rewrap or encode a copy')
    if tv:
        row('File name',path.name,'Restricted characters excluded from stem',not re.search(r'[\\/;:*¿?|“”"#$%&()=¡!Ññ><@.\-]',path.stem),2,'Rename copy')
    dv=v['codec_name']=='dvvideo' and v['codec_tag_string'].lower()=='dvh6'
    row('Video codec',v['codec_name']+' / '+v['codec_tag_string'],'MPEG-2 4:2:2 High' if az else 'DVCPRO HD 1080i60', (v['codec_name']=='mpeg2video' and v.get('profile')=='4:2:2' and v.get('level')==2) if az else dv,action='Encode from source')
    dims=(v['width'],v['height'])
    row('Stored raster',' × '.join(map(str,dims)),'1920 × 1080' if az else ('1280 × 1080 native' if ine else '1080 lines'),dims==((1920,1080) if az else (1280,1080)) if ine or az else dims[1]==1080,action='Scale only with matching display aspect')
    if not az:row('Display aspect',v.get('display_aspect_ratio','unknown'),'16:9',v.get('display_aspect_ratio')=='16:9',3 if tv else page,'No automatic crop or stretch')
    fps=Fraction(v['avg_frame_rate'])
    if not az:row('Frame rate',str(fps),'30000/1001',fps==RATE and Fraction(v['r_frame_rate'])==RATE,action='Pair 59.94p fields only. Other rates need conform review')
    else:row('Frame rate',str(fps),'Not specified',action='Confirm the intended field cadence')
    field=v.get('field_order','unknown')
    flags=cmd(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=interlaced_frame,top_field_first','-of','csv=p=0',str(path)])
    decoded=re.findall(r'^([01]),([01])',flags,re.M)
    tff=decoded.count(('1','1'))
    row('Decoded field flags',f'{tff}/{len(decoded)} TFF · stream {field}','Interlaced · top first',tff==len(decoded) if decoded else None,action='Check field sequence before conversion')
    if field=='tb' and tff:
        row('Field playback','Stream tb vs decoded TFF','Confirm field order on motion',None,page,'Check on a field-aware monitor')
    if ine or az:
        row('Chroma',v.get('pix_fmt','unknown'),'4:2:2' if az else '4:2:2 or 4:2:0',v.get('pix_fmt') in (['yuv422p'] if az else ['yuv422p','yuv420p']),action='Convert sampling, lost color cannot be restored')
    rate=int(v.get('bit_rate',0))/1e6
    row('Video rate',f'{rate:.3f} Mbps' if rate else 'Unknown','CBR · no numeric target' if az else ('100–120 Mbps' if ine else '100 Mbps nominal'),(100<=rate<=120) if ine and rate else None,action='Confirm CBR and XDCAM packaging' if az else 'Confirm nominal codec class versus measured stream rate')
    if not az:
        duration=float(v.get('duration',p['format'].get('duration',0)))
        target=30 if ine else seconds
        if not rtc:
            row('Active duration',f'{duration:.5f} s stream',f'{target:g} s active' if target else 'Contract duration needed',False if target and duration+1/float(fps)<target else None,18 if ine else 2,'Check active boundaries and frame rounding. No trimming or padding')
    if ine:
        if key=='ine':row('Raster conflict','Table on PDF p.12','Different wording on PDF p.35',None,35,'Confirm the destination revision before delivery')
        row('Picture / captions','Unverified','Safe areas, complete subtitles and legal levels',None,15,'Inspect program visually against the sheet')
    if tv:
        row('Header','Unverified','ALIS',None,2)
        row('Lip sync','Unverified','Within 10 ms',None,4)
    if rtc:row('Manual ambiguity','1880i60 and 48,000 kHz','Confirm 1080i60 and 48 kHz interpretation',None,1,'Guide also lists HD 1080i60. Check before delivery.')
    if ine and any(t['codec_name'] in ('aac','mp3','ac3') for t in audio):row('Source quality','Lossy audio','Prefer original PCM',None,19,'Request original audio if possible')
    def all_audio(test):return bool(audio) and all(test(t) for t in audio)
    def labels(k):return ', '.join(sorted({str(t.get(k,'unknown')) for t in audio})) or 'missing'
    if not az:
        row('Audio tracks',len(audio),'1 stereo pair' if ine else '16 mono tracks',len(audio)==(1 if ine else 16),action='Use approved channel map only')
        row('Channels per track',labels('channels'),'2' if ine else '1',all_audio(lambda t:t['channels']==(2 if ine else 1)),action='No invented secondary audio')
    row('PCM encoding',labels('codec_name'),'PCM 24-bit'+(' LE' if tv or rtc else ''),all_audio(lambda t:t['codec_name'] in (['pcm_s24le'] if tv or rtc else ['pcm_s24le','pcm_s24be'])),action='Convert to PCM without restoring lost detail')
    row('Sample rate',labels('sample_rate'),'48000 Hz',all_audio(lambda t:t['sample_rate']=='48000'),action='Resample')
    if tv or rtc:
        ref=3 if tv else 2
        if len(audio)==16 and all_audio(lambda t:t['channels']==1):
            hashes,silent=routing(path)
            row('Silent tracks',str(silent),'3–6 and 11–16 only',silent==[3,4,5,6,11,12,13,14,15,16],ref)
            if rtc:row('Channel copies','Decoded PCM hashes','1=7=9 and 2=8=10',hashes[0]==hashes[6]==hashes[8] and hashes[1]==hashes[7]==hashes[9],ref)
        row('Program assignment','Unverified','Spanish L/R and secondary program' if tv else 'Stereo L/R assignment',None,ref,'Audition channels. Separate 5.1 mix needs dedicated mapping')
    meter=audio_meter(path,audio)
    if az:row('Audio reference',str(meter.get('peak','?'))+' dBTP measured','−20 dBFS · method unspecified',None,1,'Do not treat dBFS as LKFS')
    else:
        i=meter.get('integrated')
        ref=9 if ine else (4 if tv else 3)
        row('Program loudness',f'{i} LUFS' if i!=None else 'Not measurable','−24 ±2 LKFS' if not rtc else 'Sign ambiguous in guide', -26<=i<=-22 if i!=None and not rtc else None,ref,'Review gain and peak headroom' if not rtc else 'Guide omits minus sign. No automatic gain')
        if ine:
            for k,label in [('M','Momentary'),('S','Short term')]:
                a=meter.get(k,{})
                row(label,f"{a.get('outside','?')} / {a.get('count',0)} outside. First {a.get('first',[])[:1]}",'−26 to −22 LKFS · screen',not a['outside'] if a.get('count') else None,10,'Review individual passages without flattening dynamics')
    return dict(file=path.name,sha256=sha(path),rows=rows,meter=meter,clearance=False)
