import json,os,sys
exec(open('tools/mailchimp_draft.py').read().split('tid=None')[0])
tid=tag_id(); out={'tag_id':tid}
api('PATCH','/campaigns/990e5d9a01',{'recipients':{'list_id':LIST,'segment_opts':{'match':'all','conditions':[{'condition_type':'StaticSegment','field':'static_segment','op':'static_not','value':tid}]}}})
c=api('GET','/campaigns/990e5d9a01?fields=recipients')
out['after_patch']=c['recipients']
json.dump(out,open('emails/log/inspect.json','w'),indent=1); print(json.dumps(out,indent=1))
