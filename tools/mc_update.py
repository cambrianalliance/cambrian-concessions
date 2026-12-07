"""Replace the content of draft campaigns with emails/update-<campaign_id>.html (drafts only; never sends)."""
import glob,os,json
src=open('tools/mailchimp_draft.py').read(); exec(src.split("for f in sorted(glob.glob")[0])
for f in sorted(glob.glob('emails/update-*.html')):
    cid=os.path.basename(f)[7:-5]
    c=api('GET',f'/campaigns/{cid}?fields=status')
    if c['status'] not in ('save','paused'): print(cid,'is',c['status'],'- not changed'); continue
    api('PUT',f'/campaigns/{cid}/content',{'html':open(f).read()})
    os.makedirs('emails/log',exist_ok=True); os.rename(f,f'emails/log/updated-{cid}.html'); print(cid,'updated')
