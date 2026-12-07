import json,os,sys
sys.argv=['x']; os.environ.setdefault('X','')
src=open('tools/mailchimp_draft.py').read().split('tid=None')[0]
exec(src)
out={}
c=api('GET','/campaigns/990e5d9a01?fields=id,status,recipients,settings.title')
out['campaign']=c
out['tag_id']=tag_id()
out['list']=api('GET',f'/lists/{LIST}?fields=stats.member_count,name')
segs=api('GET',f'/lists/{LIST}/segments?count=50&fields=segments.id,segments.name,segments.type,segments.member_count')
out['segments']=segs
os.makedirs('emails/log',exist_ok=True); json.dump(out,open('emails/log/inspect.json','w'),indent=1); print(json.dumps(out,indent=1)[:3000])
