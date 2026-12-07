"""Download the current HTML, subject and status of the Mailchimp campaigns listed in emails/fetch-request.txt."""
import json,os
src=open('tools/mailchimp_draft.py').read(); exec(src.split("for f in sorted(glob.glob")[0])
os.makedirs('emails/fetched',exist_ok=True)
for cid in [l.strip() for l in open("emails/fetch-request.txt") if l.strip() and not l.startswith("#")]:
    c=api('GET',f'/campaigns/{cid}?fields=id,status,settings.subject_line,settings.preview_text,settings.title,recipients.recipient_count,recipients.segment_text')
    h=api('GET',f'/campaigns/{cid}/content?fields=html')
    open(f'emails/fetched/{cid}.html','w').write(h.get('html',''))
    json.dump(c,open(f'emails/fetched/{cid}.json','w'),indent=1)
