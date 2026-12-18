"""Counts come from row transitions, never free text."""
import re

def totals(report):
    before=report['before']['rows']
    current=report.get('after',report['before'])['rows']
    failed={r['check'] for r in before if r['status']=='FAIL'}
    fixed=[r['check'] for r in current if r['status']=='PASS' and r['check'] in failed]
    remaining=[r['check'] for r in current if r['status']=='FAIL']
    manual=[r['check'] for r in current if r['status']=='REVIEW']
    passed=sum(r['status']=='PASS' for r in current)
    line=f'{len(failed)} original failures · {len(fixed)} fixed · {len(remaining)} failing · {passed} passing · {len(manual)} manual'
    return dict(summary=line,original_failures=len(failed),fixed=len(fixed),remaining=len(remaining),
                passing=passed,manual=len(manual),fixed_checks=fixed,open_checks=remaining,review_checks=manual)

def validate_reason(report,reason):
    m=totals(report)
    tests=[
        (r'\b(?:fixed|corrected|resolved|repaired)\s+(?:all\s+)?(\d+)\b(?=\s*(?:[.,:]|\s+(?:measured|technical|checks?|issues?|failures?|errors?|flags?)\b))','fixed'),
        (r'\b(\d+)\s+(?:measured\s+)?(?:errors?|issues?|failures?|checks?)\s+(?:were\s+)?(?:fixed|corrected|resolved)\b','fixed'),
        (r'\b(\d+)\s+(?:original|initial|previously failing)\b','original_failures'),
        (r'\b(\d+)\s+(?:remaining|unresolved)\s+(?:errors?|failures?)\b','remaining')]
    for pattern,key in tests:
        for n in re.findall(pattern,reason,re.I):
            if int(n)!=m[key]:
                raise ValueError('Count conflicts with measurements. '+m['summary']+'. Retry review with next steps only.')
    streams=report['before'].get('streams',[])
    if streams and sum(t.get('channels',0) for t in streams if t['codec_type']=='audio')==2:
        if re.search(r'\b5\.1\s+(?:ancillary|audio|mix|track|layer)|\bdownmix\s+(?:from\s+)?5\.1',reason,re.I):
            raise ValueError('Only two audio channels were measured. Retry review with channel roles left for confirmation.')
    return m
