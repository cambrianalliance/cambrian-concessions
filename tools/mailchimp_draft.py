"""Create Mailchimp draft campaigns for any new emails/outbox/*.json.
Each JSON: {"id": "...", "region": "ewni"|"scot", "subject": "...", "preview": "...", "html": "emails/outbox/x.html"}
Never sends to members: it only creates drafts. Results go to emails/log/<id>.json."""
import base64, json, os, sys, glob, urllib.request, urllib.error
KEY=os.environ.get('MAILCHIMP_API_KEY','').strip()
LIST='3d4dd953ed'; TAG='Scotland Member'
FROM_NAME='Cambrian Alliance Group'; REPLY_TO='helpdesk@cambrianalliance.co.uk'
if not KEY or '-' not in KEY: sys.exit('MAILCHIMP_API_KEY secret is missing or not in the usual key-us8 format')
DC=KEY.rsplit('-',1)[1]; BASE=f'https://{DC}.api.mailchimp.com/3.0'
AUTH='Basic '+base64.b64encode(f'any:{KEY}'.encode()).decode()
def api(method,path,body=None):
    req=urllib.request.Request(BASE+path,method=method,data=json.dumps(body).encode() if body is not None else None,
        headers={'Authorization':AUTH,'Content-Type':'application/json'})
    try:
        with urllib.request.urlopen(req,timeout=60) as r:
            t=r.read().decode(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        raise SystemExit(f'Mailchimp {method} {path} failed: {e.code} {e.read().decode()[:500]}')
def tag_id():
    off=0
    while True:
        r=api('GET',f'/lists/{LIST}/segments?type=static&count=1000&offset={off}&fields=segments.id,segments.name,total_items')
        for s in r['segments']:
            if s['name'].strip().lower()==TAG.lower(): return s['id']
        off+=1000
        if off>=r['total_items']: raise SystemExit(f'Tag "{TAG}" not found in audience {LIST}')
SEG_NAME='Eng, Wales & NI (not Scotland)'
def ewni_segment(tid):
    off=0
    while True:
        r=api('GET',f'/lists/{LIST}/segments?type=saved&count=1000&offset={off}&fields=segments.id,segments.name,total_items')
        for s in r['segments']:
            if s['name']==SEG_NAME: return s['id']
        off+=1000
        if off>=r['total_items']: break
    seg=api('POST',f'/lists/{LIST}/segments',{'name':SEG_NAME,'options':{'match':'all','conditions':[{'condition_type':'StaticSegment','field':'static_segment','op':'static_not','value':tid}]}})
    return seg['id']
def recipients(region,tid):
    if region=='scot':
        return {'list_id':LIST,'segment_opts':{'match':'all','conditions':[{'condition_type':'StaticSegment','field':'static_segment','op':'static_is','value':tid}]}}
    return {'list_id':LIST,'segment_opts':{'saved_segment_id':ewni_segment(tid)}}
tid=None
for f in sorted(glob.glob('emails/outbox/*.json')):
    job=json.load(open(f)); logf=f"emails/log/{job['id']}.json"
    if os.path.exists(logf): continue
    tid=tid or tag_id()
    camp=api('POST','/campaigns',{
        'type':'regular',
        'recipients':recipients(job['region'],tid),
        'settings':{'subject_line':job['subject'],'preview_text':job.get('preview',''),'title':job['id'],'from_name':FROM_NAME,'reply_to':REPLY_TO,'auto_footer':False}})
    api('PUT',f"/campaigns/{camp['id']}/content",{'html':open(job['html']).read()})
    out={'campaign_id':camp['id'],'web_id':camp.get('web_id'),'edit_url':f"https://{DC}.admin.mailchimp.com/campaigns/edit?id={camp.get('web_id')}",'recipients':camp['recipients'].get('recipient_count'),'status':'draft'}
    os.makedirs('emails/log',exist_ok=True); json.dump(out,open(logf,'w'),indent=1); print(job['id'],out)
