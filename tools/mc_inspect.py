import json,os,sys
src=open('tools/mailchimp_draft.py').read(); exec(src.split("for f in sorted(glob.glob")[0])
tid=tag_id(); out={'tag_id':tid}
api('PATCH','/campaigns/990e5d9a01',{'recipients':recipients('ewni',tid)})
c=api('GET','/campaigns/990e5d9a01?fields=recipients')
out['after_patch']={k:c['recipients'].get(k) for k in ('recipient_count','segment_opts','segments')}
json.dump(out,open('emails/log/inspect.json','w'),indent=1); print(json.dumps(out,indent=1))
