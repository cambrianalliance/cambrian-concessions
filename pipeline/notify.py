"""Open a GitHub issue for each new update (with the WhatsApp PDF and Mailchimp draft links), and one for warnings."""
import json, os, urllib.request, urllib.parse
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO=os.environ.get('GITHUB_REPOSITORY','cambrianalliance/cambrian-concessions'); ASSIGN=['cambrianalliance']; TOKEN=os.environ['GITHUB_TOKEN']
RAW=f'https://raw.githubusercontent.com/{REPO}/main/'
def gh(method,path,body=None):
    r=urllib.request.Request('https://api.github.com'+path,method=method,data=json.dumps(body).encode() if body else None,
        headers={'Authorization':f'Bearer {TOKEN}','Accept':'application/vnd.github+json'})
    with urllib.request.urlopen(r) as f: return json.loads(f.read() or b'{}')
def rel(p): return urllib.parse.quote(os.path.relpath(p,ROOT))
n=json.load(open(f'{ROOT}/out/notify.json'))
for u in n['updates']:
    log=f"{ROOT}/emails/log/{u['email']}.json"; mc=json.load(open(log)) if os.path.exists(log) else None
    body=f"""**{u['region']} · {u['title']}** · {u['lines']} lines · {u['cards']} cards

**WhatsApp PDF:** [{os.path.basename(u['pdf'])}]({RAW}{rel(u['pdf'])})
**Mailchimp draft:** {('[open draft]('+mc['edit_url']+')') if mc else 'not created, check the Mailchimp step in the Actions log'}
**A–Z page:** {u['az']} (already live)

![card 1]({RAW}{rel(u['png'])})

Nothing has been sent to members. Check the draft, send it from Mailchimp, then post the PDF to the WhatsApp broadcast. Close this issue when done."""
    gh('POST',f'/repos/{REPO}/issues',{'title':f"New: {u['region']} · {u['title']}",'body':body,'labels':['concessions'],'assignees':ASSIGN})
if n['warnings']:
    title='Concessions check: needs a look'
    open_=gh('GET',f'/repos/{REPO}/issues?state=open&labels=check&per_page=50')
    body='\n'.join('- '+w for w in n['warnings'])
    ex=[i for i in open_ if i['title']==title]
    if ex: gh('POST',f"/repos/{REPO}/issues/{ex[0]['number']}/comments",{'body':body})
    else: gh('POST',f'/repos/{REPO}/issues',{'title':title,'body':body,'labels':['check'],'assignees':ASSIGN})
