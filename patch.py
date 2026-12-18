from qc import *
from pathlib import Path

def plan(src,key,report):
    info=probe(src);v=next(t for t in info['streams'] if t['codec_type']=='video')
    tracks=[t for t in info['streams'] if t['codec_type']=='audio']
    if len(tracks)!=1 or tracks[0]['channels']!=2:raise ValueError('Automatic patch requires a single approved stereo pair')
    extras=[t for t in info['streams'] if t['codec_type'] not in ('video','audio')]
    if extras and not (key.startswith('custom-') and all(t['codec_type']=='data' and t.get('codec_tag_string')=='rtmd' for t in extras)):
        raise ValueError('Unrecognized ancillary tracks require manual conform')
    if v.get('color_transfer') in ('smpte2084','arib-std-b67') or any(t.get('rotation') for t in v.get('side_data_list',[])):raise ValueError('HDR or rotation requires manual color and geometry review')
    if any(abs(float(t.get('start_time',0)))>.001 for t in [v,*tracks]):raise ValueError('Nonzero start. Preserve time offsets in editorial conform')
    if not any(x['status']=='FAIL' for x in report['rows']):raise ValueError('No failed checks to patch')
    options=['ffmpeg','-nostdin','-v','error','-n','-i',str(src),'-map','0:v:0']
    notes=[];fps=Fraction(v['avg_frame_rate']);field=v.get('field_order')
    is60=fps==2*RATE and field=='progressive'
    native=fps==RATE and field in ('tt','bt')
    video_ok=(is60 or native) and v.get('display_aspect_ratio')=='16:9' and Fraction(v['r_frame_rate'])==fps
    if video_ok:
        times=cmd(['ffprobe','-v','error','-select_streams','v:0','-show_entries','frame=best_effort_timestamp_time','-of','csv=p=0',str(src)])
        pts=[float(x.split(',')[0]) for x in times.splitlines() if x.split(',')[0]]
        video_ok=bool(pts) and all(abs(t-i/float(fps))<.0001 for i,t in enumerate(pts)) and (not is60 or len(pts)%2==0)
    if key.startswith('custom-'):
        from learning import custom_plan
        return custom_plan(key,report,options,v,tracks,video_ok,is60,native)
    video_fail=any(x['status']=='FAIL' and x['check'] in ('Video codec','Stored raster','Frame rate','Decoded field flags','Chroma','Video rate') for x in report['rows'])
    if video_ok and video_fail:
        az=key=='azteca';width=1920 if az else 1280
        filters=[f'scale={width}:1080:flags=lanczos:interl={int(native)}','format=yuv422p']
        if is60:filters.append('tinterlace=mode=interleave_top:flags=vlpf')
        filters+=['setfield=tff','setsar=1' if az else 'setsar=3/2']
        options+=['-vf',','.join(filters),'-c:v','mpeg2video' if az else 'dvvideo','-pix_fmt','yuv422p','-flags','+ildct+ilme','-top','1','-threads','4']
        if az:
            options+=['-b:v','50M','-maxrate','50M','-minrate','50M','-bufsize','17825792']
            notes.append('50 Mbps is a trial encoder setting, not stated by the Azteca PDF. Check XDCAM compatibility.')
        notes.append('59.94p paired into upper-first fields' if is60 else 'Interlaced scale preserving field order')
        if v['height']<1080:notes.append('Upscale cannot restore native detail')
    else:
        options+=['-c:v','copy']
        notes.append('Picture copied. No guessed cadence, field order or crop. Unresolved video flags remain.')
    gain=0
    m=report['meter']
    if key in ('demo','ine','televisa') and m and not -26<=m['integrated']<=-22:
        g=round(-24-m['integrated'],2)
        if abs(g)<=18 and m['peak']+g<=-1:gain=g
        else:notes.append('Gain withheld due to peak headroom or gain limit')
    af=f'volume={gain}dB,aresample=48000'
    if key=='rtc':
        chains=['[0:a:0]'+af+',asplit=16'+''.join(f'[a{i}]' for i in range(16))]
        for i in range(16):
            mix='c0' if i in (0,6,8) else 'c1' if i in (1,7,9) else '0*c0'
            chains.append(f'[a{i}]pan=mono|c0={mix}[out{i}]')
        options+=['-filter_complex',';'.join(chains)]
        for i in range(16):options+=['-map',f'[out{i}]']
        notes.append('RTC p.2 stereo duplication only. Verify listening and assignment.')
    else:
        options+=['-map','0:a:0','-af',af]
        if key=='televisa':notes.append('No secondary audio supplied. Do not fabricate 16-track program.')
    options+=['-c:a','pcm_s24le','-ar','48000','-f','mov']
    notes.append(f'PCM 24-bit / 48 kHz · {gain:+g} dB static gain. Confirm dynamics and sync.')
    if tracks[0]['codec_name'] in ('aac','mp3','ac3','opus'):notes.append('Lossy input. PCM output cannot recover lost audio.')
    return options,notes

def patch(src,key,before,out,seconds=None):
    if sha(src)!=before['sha256']:raise ValueError('Input changed')
    args,notes=plan(src,key,before)
    out.mkdir(exist_ok=False)
    dst=out/'SPOT.mov'
    (out/'plan.json').write_text(json.dumps(dict(arguments=args+[str(dst)],notes=notes),indent=2))
    cmd(args+[str(dst)])
    cmd(['ffmpeg','-nostdin','-v','error','-xerror','-i',str(dst),'-map','0:v','-map','0:a','-f','null','-'])
    if sha(src)!=before['sha256']:raise ValueError('Source changed during render')
    result=check(dst,key,seconds)
    for issue in before['rows']:
        if issue['check']=='Audio layout' and issue['status']=='REVIEW':
            for row in result['rows']:
                if row['check']=='Audio layout' and row['status']=='PASS':
                    row.update(status='REVIEW',actual='2 channels · verify original L/R',action='Audition the original pair. Output tags do not prove the mix.')
        if issue['check'] in ('Source quality','Camera metadata','Scan evidence') and not any(x['check']=='Source quality' for x in result['rows']):result['rows'].append(issue)
    old,new=probe(src),probe(dst)
    def duration(info,kind):
        s=next(t for t in info['streams'] if t['codec_type']==kind)
        return float(s.get('duration',info['format']['duration']))
    if any('original cadence' in note for note in notes):
        def pts(movie):
            data=cmd(['ffprobe','-v','error','-select_streams','v:0','-show_entries','packet=pts_time','-of','csv=p=0',str(movie)])
            return sorted(float(line.split(',')[0]) for line in data.splitlines() if line)
        a,b=pts(src),pts(dst)
        if not a or len(a)!=len(b) or any(abs(i-j)>.0001 for i,j in zip(a,b)):
            raise ValueError('Video timestamp mismatch. Reject candidate.')
        notes.append(f'{len(a)} presentation timestamps preserved within 0.1 ms')
    for kind,limit in [('video',.002),('audio',.03)]:
        delta=duration(new,kind)-duration(old,kind)
        if abs(delta)>limit:raise ValueError(f'{kind} duration drift {delta:.6f}s. Reject candidate.')
        notes.append(f'{kind.title()} stream length change {delta*1000:+.2f} ms')
    return result,notes
