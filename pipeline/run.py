"""Hourly concessions check (England, Wales & NI from CPE; Scotland from CPS + Part 7).
Builds WhatsApp PDF, A–Z page and a Mailchimp email (outbox) for each new update.
Writes out/notify.json for the notify step. Never sends anything to members."""
import os, re, json, html, datetime, hashlib, sys, traceback
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from playwright.sync_api import sync_playwright
import cards, az, email_block as EB, scot_parse as SP
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGES='https://cambrianalliance.github.io/cambrian-concessions/'
STATE=f'{ROOT}/data/state'; os.makedirs(STATE,exist_ok=True)
MONTHS=['january','february','march','april','may','june','july','august','september','october','november','december']
def M(m): return MONTHS[m-1].capitalize()
def Mon(m): return M(m)[:3]
def ordn(d): return f"{d}{'th' if 11<=d%100<=13 else {1:'st',2:'nd',3:'rd'}.get(d%10,'th')}"
def prev_ym(ym):
    y,m=map(int,ym.split('-')); return f'{y-1}-12' if m==1 else f'{y}-{m-1:02d}'
def load(n,default):
    p=f'{STATE}/{n}.json'
    return json.load(open(p)) if os.path.exists(p) else default
def save(n,d): json.dump(d,open(f'{STATE}/{n}.json','w'),indent=1,ensure_ascii=False)
NOTIFY=[]; WARN=[]; BROWSER=[None]
def wrap_page(block,title):
    head=open(f'{ROOT}/current.html').read(); head=head[:head.index('<body>')+len('<body>\n')]
    head=re.sub(r'<title>.*?</title>',f'<title>{html.escape(title)} | Cambrian Alliance</title>',head)
    return head+block+'\n</body>\n</html>\n'
def cells(r): return [re.sub(r'\s+',' ',html.unescape(re.sub('<[^>]+>','',c))).strip() for c in re.findall(r'<t[dh][^>]*>(.*?)</t[dh]>',r,re.S)]
def num(f):
    m=re.search(r'([\d.]+)\s*(mcg|microgram|nanogram|mg|g)?',f)
    if not m: return 0
    v=float(m.group(1)); u=m.group(2) or 'mg'
    return v*1000 if u=='g' else (v/1000 if u in ('mcg','microgram') else (v/1e6 if u=='nanogram' else v))
def pk(p):
    m=re.match(r'[\d.]+',p); return float(m.group(0)) if m else 0
SOFT={'Phenoxymethylpenicillin':'Phenoxymethyl­penicillin'}
def short(f): return f.replace('modified-release','MR').replace('gastro-resistant','GR').replace('sugar free','SF')
def group(rows):
    rows=sorted(rows,key=lambda r:(r['name'].lower(),num(r['form']),r['form'],pk(r['pack'])))
    gs=[]
    for r in rows:
        if gs and gs[-1]['name']==r['name']: gs[-1]['items'].append(r)
        else: gs.append({'name':r['name'],'items':[r]})
    return gs

# ---------------- England, Wales & NI ----------------
ORD={'rolled':0,'1st':1,'2nd':2,'3rd':3,'4th':4,'5th':5,'6th':6,'7th':7,'final':9}
LABEL={0:'Rolled over',1:'1st update',2:'2nd update',3:'3rd update',4:'4th update',5:'5th update',6:'6th update',7:'7th update',9:'Final update'}
def show_name(nm):
    # How a Scottish medicine name is shown: fix CPS's misspelling, and space out combinations so they wrap at the slash
    nm=re.sub(r'(?i)hydrochorothiazide','Hydrochlorothiazide',nm)
    return re.sub(r'\s*/\s*',' / ',nm)
def classify(url,title=''):
    m=re.search(r'/our-news/rolled-over-price-concessions-for-([a-z]+)-(\d{4})',url)
    if m and m.group(1) in MONTHS: return f'{m.group(2)}-{MONTHS.index(m.group(1))+1:02d}',0
    m=re.search(r'/our-news/([a-z]+)-(\d{4})-price-concessions-(1st|2nd|3rd|4th|5th|6th|7th|final)',url)
    if m and m.group(1) in MONTHS: return f'{m.group(2)}-{MONTHS.index(m.group(1))+1:02d}',ORD[m.group(3)]
    # CPE sometimes publishes an update at a numbered address (e.g. /our-news/789730/): fall back to its title
    t=re.sub(r'\s+',' ',html.unescape(title or '')).strip().lower()
    m=re.search(r'rolled over price concessions for ([a-z]+) (\d{4})',t)
    if m and m.group(1) in MONTHS: return f'{m.group(2)}-{MONTHS.index(m.group(1))+1:02d}',0
    m=re.search(r'\b([a-z]+) (\d{4}) price concessions (1st|2nd|3rd|4th|5th|6th|7th|final) update',t)
    if m and m.group(1) in MONTHS: return f'{m.group(2)}-{MONTHS.index(m.group(1))+1:02d}',ORD[m.group(3)]
    return None
def parse_article(src):
    lines=[]
    for tb in re.findall(r'<table[^>]*>(.*?)</table>',src,re.S):
        rows=[cells(r) for r in re.findall(r'<tr[^>]*>(.*?)</tr>',tb,re.S)]
        if not rows or not rows[0] or 'drug' not in rows[0][0].lower(): continue
        for c in rows[1:]:
            if len(c)<3 or not c[0]: continue
            price=[m.group(1) for x in c[1:] for m in [re.match(r'£\s?([\d,]+\.\d\d)',x)] if m]
            if not price: continue
            lines.append((c[0],c[1],'£'+price[-1].replace(',','')))
    return lines
def ewni(get, feed_items, page_links):
    st=load('ewni',{'months':{},'processed':[],'warned':[]})
    cands={}
    for t,link,date in feed_items:
        c=classify(link,t); link=link.rstrip('/')
        if c: cands[link]=(c,date)
    for link in page_links:
        c=classify(link)
        link=link.rstrip('/')  # CPE links the same article with and without a trailing slash
        if c and link not in cands: cands[link]=(c,None)
    todo=sorted([(c,l,d) for l,(c,d) in cands.items() if l not in st['processed'] and l+'/' not in st['processed']],key=lambda x:(x[0][0],x[0][1]))
    for (ym,o),url,date in todo:
        src=get(url); lines=parse_article(src)
        if not lines:
            if url not in st['warned']:
                WARN.append(f'Could not read a concessions table from {url}. Nothing was built for it.'); st['warned'].append(url)
            continue
        pub=re.search(r'"datePublished":"(\d{4}-\d\d-\d\d)',src)
        d=datetime.datetime.strptime(date,'%a, %d %b %Y %H:%M:%S %z').date() if date else (datetime.date.fromisoformat(pub.group(1)) if pub else datetime.date.today())
        mon=st['months'].setdefault(ym,{'updates':[]})
        # CPE repeats earlier tables (e.g. the rollovers) inside later update articles: keep only lines that are new or re-priced
        if o==9:
            # The 'final update' is CPE's full list for the month, not new lines: check it against what we've sent, build nothing
            already=month_lines(st,ym)
            miss=[l for l in lines if not ((l[0],l[1]) in already and already[(l[0],l[1])]['price']==l[2])]
            if miss:
                WARN.append(f"CPE's final list for {ym} has {len(miss)} line(s) we haven't sent ({'; '.join(f'{a} {b} {c}' for a,b,c in miss[:10])}). Nothing was built: ask Claude to add them. [Final list]({url})")
            st['processed'].append(url); save('ewni',st); continue
        if o>0:
            already=month_lines(st,ym,upto=o)
            lines=[l for l in lines if not ((l[0],l[1]) in already and already[(l[0],l[1])]['price']==l[2])]
            if not lines: st['processed'].append(url); save('ewni',st); continue
        mon['updates']=[u for u in mon['updates'] if u['ord']!=o]+[{'ord':o,'url':url,'date':d.isoformat(),'lines':lines}]
        mon['updates'].sort(key=lambda u:u['ord'])
        build_ewni_update(st,ym,o,d,lines)
        st['processed'].append(url); save('ewni',st)
    if todo: build_ewni_az(st)
    save('ewni',st)
def month_lines(st,ym,upto=None):
    merged={}
    for u in st['months'].get(ym,{}).get('updates',[]):
        if upto is not None and u['ord']>=upto: break
        for d,p,pr in u['lines']:
            k=(d,p); was=merged[k]['price'] if k in merged and merged[k]['price']!=pr else ''
            merged[k]={'price':pr,'ord':u['ord'],'was':was or (merged[k]['was'] if k in merged else '')}
    return merged
def prev_keys(st,ym):
    p=st['months'].get(prev_ym(ym))
    if not p or p.get('incomplete'): return None
    return {(d,pk_) for u in p['updates'] for d,pk_,_ in u['lines']}|{tuple(x) for x in p.get('keys',[])}
COMBO=re.compile(r'^(\D+?) (\S*\d\S*) / (\D+?) (\S*\d\S*) (.+)$')
def combo(d):
    # 'Lisinopril 10mg / Hydrochlorothiazide 12.5mg tablets' -> 'Lisinopril / Hydrochlorothiazide' | '10mg / 12.5mg tablets'
    m=COMBO.match(d)
    return (f'{m[1]} / {m[3]}', short(f'{m[2]} / {m[4]} {m[5]}')) if m else None
def card_split(d):
    # the name is everything before the first word with a number in it, e.g. 'Alendronic acid' | '70mg tablets'
    c=combo(d)
    if c: return c
    w=d.split(' ')
    for i,t in enumerate(w):
        if i and re.search(r'\d',t): return ' '.join(w[:i]), short(' '.join(w[i:]))
    return w[0], short(' '.join(w[1:]))
def az_split(d):
    c=combo(d)
    if c: return c
    w=d.split(' ')
    for i,t in enumerate(w):
        if re.search(r'\d',t): return ' '.join(w[:i]), short(' '.join(w[i:]))
    return d,''
def build_ewni_update(st,ym,o,d,lines):
    y,m=map(int,ym.split('-')); pm=int(prev_ym(ym)[5:])
    before=month_lines(st,ym,upto=o); prev=prev_keys(st,ym)
    if prev is None and o!=0: WARN.append(f'No {M(pm)} list saved, so NEW tags could not be worked out for {M(m)}.')
    rows=[]
    for dr,p,pr in lines:
        n,f=card_split(dr); k=(dr,p)
        was=before[k]['price'] if k in before and before[k]['price']!=pr else ''
        new= o!=0 and prev is not None and k not in prev and k not in before
        rows.append({'name':SOFT.get(n,n),'form':f,'pack':p,'price':pr,'was':was,'new':new})
    gs=group(rows); label=LABEL[o]
    sub_label=f'Rolled over from {M(pm)}' if o==0 else label
    title=f'{M(m)} price concessions'; sub=f'England, Wales & N. Ireland · {sub_label} · {d.day} {M(d.month)}'
    slug=f'ewni-{ym}-{"rollover" if o==0 else label.split()[0].lower()}'
    pdfname=f"{M(m)} price concessions - {'rolled over from '+M(pm) if o==0 else label.lower()} ({d.day} {Mon(d.month)}).pdf"
    pdf=f'{ROOT}/out/{ym}/{pdfname}'
    mx=st['months'][ym]; xtra=[(x['heading'],x.get('sub',f'England, Wales & N. Ireland · {x["rows"][0].get("added","Amended")}'),group([dict(r,new=False) for r in x['rows']]),(mx.get('notes') or [''])[0]) for x in mx.get('extra',[]) if not x.get('communicated')]
    n=cards.build(gs,title,sub,pdf,f'{ROOT}/out/{ym}/{slug}-png',show_key=any(r['new'] for r in rows),browser=BROWSER[0],extra=xtra)
    anynew=any(r['new'] for r in rows)
    key=f'{len(rows)} lines in this update · '+(f'{EB.NEWTAG} not on concession last month · ' if anynew else '')+'MR modified-release · GR gastro-resistant · SF sugar free'
    blk=EB.block(gs,title,sub,key)
    art='<a href="https://ecassweb.co.uk/news/article/984" style="color:#1e3958;">e-CASS Web article</a>'
    if o==0: intro=f'The following lines have had price concessions rolled over from {M(pm)} into {M(m)}, for England, Wales &amp; Northern Ireland.</p>\n<p style="margin:0 0 20px;">They are now available to view below or in our rolling monthly {art}, where you will see a full, searchable monthly A–Z list.'
    else: intro=f'The {label.split()[0].lower()} {M(m)} price concessions update for lines in England, Wales &amp; Northern Ireland has been reported and is now available to view below or in our rolling monthly {art}, where you will see a full, searchable monthly A–Z list.'
    subj=f'❗Price Concessions - {Mon(m)} rollovers - Eng, Wales & N. Ireland' if o==0 else f'❗Price Concessions - {label.split()[0].lower()} {Mon(m)} update - Eng, Wales & N. Ireland'
    preview=f'{len(rows)} lines have had concessions rolled over to {M(m)}' if o==0 else f'{len(rows)} lines in the {label.split()[0].lower()} {M(m)} update'
    em=EB.shell(blk,intro)
    for hd,_,xg,note in xtra: em=em.replace('<!-- footer banner slot -->','<tr><td style="padding:0;">'+EB.amended_block(hd,[i for g in xg for i in g['items']],note)+'</td></tr>\n<!-- footer banner slot -->')
    outbox(slug,'ewni',subj,preview,em)
    NOTIFY.append({'region':'England, Wales & N. Ireland','title':f'{M(m)} {"rollovers" if o==0 else label.lower()} ({d.day} {Mon(d.month)})','lines':len(rows),'cards':n,'pdf':pdf,'png':f'{ROOT}/out/{ym}/{slug}-png/card-1.png','email':slug,'az':PAGES+'current.html'})
def build_ewni_az(st):
    yms=sorted(st['months'])
    for ym in yms[-3:]:
        y,m=map(int,ym.split('-')); pm=int(prev_ym(ym)[5:]); prev=prev_keys(st,ym)
        mon=st['months'][ym]
        if not mon.get('updates'): continue
        merged=month_lines(st,ym); rows=[]; adjust=mon.get('adjust',{})
        for (dr,p),v in merged.items():
            n,f=az_split(dr); o=v['ord']; a=adjust.get(f'{dr}|{p}')
            rows.append({'name':n,'form':f+(' *' if a else ''),'pack':p,'price':a['price'] if a else v['price'],'was':v['price'] if a else v['was'],'added':LABEL[o],'ro':o==0,'new':o!=0 and prev is not None and (dr,p) not in prev})
        gs=group(rows); last=max(datetime.date.fromisoformat(u['date']) for u in mon['updates'])
        order=[LABEL[k] for k in (9,7,6,5,4,3,2,1,0)]
        key=(f'<span style="font-weight:800">{len(rows)} concessions this month</span>\n'+(f'<span><span class="ca-new" style="margin:0">NEW</span> Not on concession in {M(pm)}</span>\n' if any(r['new'] for r in rows) else '')+
             f'<span><span class="ca-ro" style="font-size:13px">Rolled over</span> Granted in {M(pm)}, carried into {M(m)}</span>\n<span>MR modified-release · GR gastro-resistant · SF sugar free</span>')
        src=f'Source: Community Pharmacy England, from DHSC price concession announcements. Concession prices apply to {M(m)} {y} only. Prices are also shown live on e-CASS Web, in searches and on your order pad.'
        pink='<div class="ca-pink"><b>How did concessions affect your profit?</b> Your purchasing profit report is out on the 7th. Chat to your Business Manager to go through it.</div>'
        tabs=[]
        for t in yms[-3:][::-1]:
            ty,tm=map(int,t.split('-')); tabs.append((f'{M(tm)} {ty}','current.html' if t==yms[-1] else f'concessions-{t}.html',t==ym))
        blk=az.page(gs,order,f'{M(m)} {y} price concessions',f'England, Wales & N. Ireland · All concessions A–Z · Last update – {ordn(last.day)} {Mon(last.month)}','Update #',key,src,pink,heads={'Rolled over':f'Rolled over from {M(pm)}'},tabs=tabs,extra=mon.get('extra'),notes=[html.escape(n) for n in mon.get('notes',[])])
        page=wrap_page(blk,'Price concessions A–Z')
        open(f'{ROOT}/concessions-{ym}.html','w').write(page)
        if ym==yms[-1]:
            open(f'{ROOT}/current.html','w').write(page); open(f'{ROOT}/index.html','w').write(page)

# ---------------- Scotland ----------------
def parse_cps(src):
    upd=re.search(r'Updated:\s*\w+,\s*(\w+ \d+, \d{4})',src)
    d=datetime.datetime.strptime(upd.group(1),'%B %d, %Y').date() if upd else None
    out=[]
    for r in re.findall(r'<tr[^>]*>(.*?)</tr>',src,re.S)[1:]:
        c=cells(r)
        if len(c)>=3 and c[2].isdigit(): out.append(dict(raw=c[0],pack=c[1],pence=int(c[2])))
    return d,out
def parse_p7(src):
    out=[]
    for it in src.split('<li class="result-item">')[1:]:
        t=re.search(r'<h4>(.*?)</h4>',it,re.S); pr=re.search(r'class="h4">(\d+)p',it)
        if t and pr: out.append((html.unescape(t.group(1)).strip(),int(pr.group(1))))
    return out
def toks(t):
    t=t.lower().replace('hydrochorothiazide','hydrochlorothiazide').replace('gastro-resistant','gr').replace('modified-release','mr').replace('sugar free','sf').replace('microgram','mcg').replace('125mg5ml','125mg/5ml')
    return set(re.sub(r'[^a-z0-9./%]+',' ',t).split())
def nums(t):
    # '2.50' and '2.5' are the same strength (CPS sometimes writes trailing zeros)
    return {x.rstrip('0').rstrip('.') if '.' in x else x for x in re.findall(r'\d+(?:\.\d+)?',t.replace(',',''))}
FORMWORDS=['tablets','capsules','oral solution','oral suspension','cream','gel','eye drops','eye ointment','ampoules','pessary','spray','dispersible','orodispersible','buccal','effervescent','gastro-resistant','modified-release']
def match_p7(line,p7):
    n,f=SP.parse(line['raw']); n=n.lower().replace('hydrochorothiazide','hydrochlorothiazide')
    want=nums(f)|nums(line['pack']); first=re.split(r'[ /]',n)[0]
    fl=f.lower().replace('gr ','gastro-resistant ').replace('mr ','modified-release ').replace(' gr',' gastro-resistant').replace(' mr',' modified-release')
    best=None; bs=-1
    for t,pr in p7:
        tl=t.lower()
        if not tl.startswith(first) or not want<=nums(tl): continue
        sc=3*sum(1 for w in n.replace('/',' ').split() if w in tl.replace('/',' ').split())+sum(1 for w in FORMWORDS if (w in fl)==(w in tl))+(2 if ('sf' in fl.split())==('sugar free' in tl) else 0)-0.1*len(nums(tl)-want)
        if sc>bs: bs=sc; best=(t,pr)
    return best
def scotland(get):
    st=load('scot',{'months':{},'warned':[]})
    d,lines=parse_cps(get('https://members.cps.scot/adjusted-prices/'))
    if not d or len(lines)<20:
        WARN.append('Could not read the CPS adjusted prices page. Nothing was built for Scotland.'); return
    # Which month is this list for? CPS finalises a month's prices just after it ends, before the next
    # month's Part 7 is out. So if Part 7 for the update's month isn't published yet, it belongs to the month before.
    def part7(yy,mm):
        f=f'{STATE}/part7-{yy}-{mm:02d}.json'
        if os.path.exists(f): return f   # frozen: Part 7 can be updated later in the month to include adjusted prices
        rows=parse_p7(get(f'https://publichealthscotland.scot/resources-and-tools/medical-practice-and-pharmaceuticals/scottish-drug-tariff/drugs-and-preparations/search-part-7/{MONTHS[mm-1]}-{yy}/',wait='li.result-item'))
        if len(rows)<500: return None
        json.dump(rows,open(f,'w')); return f
    y,m=d.year,d.month; p7f=part7(y,m)
    if not p7f:
        y,m=(y-1,12) if m==1 else (y,m-1); p7f=part7(y,m)
        if p7f and f'month:{d}' not in st['warned']:
            st['warned'].append(f'month:{d}'); WARN.append(f'Scotland: the CPS list dated {d.day} {M(d.month)} was treated as {M(m)} prices, because {M(d.month)} Part 7 isn\'t out yet. Check the CPS email wording agrees.')
    if not p7f: WARN.append('Could not read Part 7, so Scotland was not checked.'); return
    ym=f'{y}-{m:02d}'
    p7=json.load(open(p7f))
    adj={}; carried=[]
    for ln in lines:
        b=match_p7(ln,p7)
        if not b:
            k='nomatch:'+ln['raw']+'|'+ln['pack']
            if k not in st['warned']: WARN.append(f"Scotland: couldn't find {ln['raw']} ({ln['pack']}) in Part 7, so it was left out."); st['warned'].append(k)
            continue
        # key without CPS's '(NEW)' marker: CPS drops it in later updates, and it's still the same line
        if ln['pence']>b[1]: adj[SP.NEW_RE.sub('',ln['raw']).strip()+'|'+ln['pack']]=ln
        else: carried.append(ln)  # at tariff: the 1st-of-month list we don't publish
    mon=st['months'].setdefault(ym,{'published':{},'updates':[]})
    seen=set(mon.setdefault('carried',[]))
    for ln in carried:
        n,f=SP.parse(ln['raw']); c='|'.join(SP.key(n,f,ln['pack']))
        if c not in seen: mon['carried'].append(c); seen.add(c)
    changed=[k for k,v in adj.items() if mon['published'].get(k,{}).get('pence')!=v['pence']]
    removed=[k for k in mon['published'] if k not in adj and mon['published'][k].get('live',True)]
    if changed:
        n=len(mon['updates'])+1; label=f'{ordn(n)} update'
        rows=[]; prev=SP.prev_keys(st,ym)
        # 'was': a line already published this month whose adjusted price has gone up shows its earlier price
        wasp={k:mon['published'][k]['pence'] for k in changed if k in mon['published'] and adj[k]['pence']>mon['published'][k]['pence']}
        for k in changed:
            nm,f=SP.parse(adj[k]['raw']); rows.append({'name':show_name(nm),'form':f,'pack':adj[k]['pack'],'price':f"£{adj[k]['pence']/100:,.2f}",'was':f"£{wasp[k]/100:,.2f}" if k in wasp else '','new':SP.is_new_line(adj[k]['raw'],adj[k]['pack'],prev)})
        gs=group(rows); title=f'{M(m)} adjusted prices'; sub=f'Scotland · {label} · {d.day} {M(m)}'
        slug=f'scot-{ym}-{d.day:02d}'
        pdf=f'{ROOT}/out/{ym}/{M(m)} adjusted prices - Scotland - {label} ({d.day} {Mon(m)}).pdf'
        cn=cards.build(gs,title,sub,pdf,f'{ROOT}/out/{ym}/{slug}-png',show_key=any(r['new'] for r in rows),browser=BROWSER[0],key_text='Not on adjusted prices last month')
        blk=EB.block(gs,title,sub,f'{len(rows)} lines in this update · MR modified-release · GR gastro-resistant · SF sugar free')
        art='<a href="https://ecassweb.co.uk/news/article/981" style="color:#1e3958;">e-CASS Web article</a>'
        intro=f'The {label} for {M(m)} adjusted prices for lines in Scotland has been reported and is now available to view below or in our rolling monthly {art}, where you will see a full, searchable monthly A–Z list.'
        outbox(slug,'scot',f'❗Adjusted Prices - {ordn(n)} {Mon(m)} update - Scotland',f'{len(rows)} lines',EB.shell(blk,intro))
        NOTIFY.append({'region':'Scotland','title':f'{M(m)} adjusted prices, {label} ({d.day} {Mon(m)})','lines':len(rows),'cards':cn,'pdf':pdf,'png':f'{ROOT}/out/{ym}/{slug}-png/card-1.png','email':slug,'az':PAGES+'scotland.html'})
        for k in changed:
            mon['published'][k]={'pence':adj[k]['pence'],'label':label,'raw':adj[k]['raw'],'pack':adj[k]['pack']}
            if k in wasp: mon['published'][k]['was']=wasp[k]
        mon['updates'].append({'date':d.isoformat(),'label':label,'keys':changed})
    for k in removed: mon['published'].pop(k,None)
    if changed or removed or not os.path.exists(f'{ROOT}/scotland.html'): build_scot_az(st)
    save('scot',st)
def build_scot_az(st):
    yms=sorted(st['months'])[-3:]
    for ym in yms:
        y,m=map(int,ym.split('-')); mon=st['months'][ym]
        tabs=[(f'{M(int(t[5:]))} {t[:4]}','scotland.html' if t==yms[-1] else f'scotland-{t}.html',t==ym) for t in yms[::-1]]
        rows=[]; prev=SP.prev_keys(st,ym) if ym==yms[-1] else set()   # NEW badges on the current month only; past months stay as published
        for k,v in mon['published'].items():
            nm,f=SP.parse(v['raw']); nm=show_name(nm)
            rows.append({'name':nm,'form':f,'pack':v['pack'],'price':f"£{v['pence']/100:,.2f}",'was':f"£{v['was']/100:,.2f}" if v.get('was') else '','added':v['label'],'ro':False,'new':bool(prev) and SP.is_new_line(v['raw'],v['pack'],prev)})
        gs=group(rows)
        ups=mon['updates']; order=[u['label'] for u in reversed(ups)]
        heads={u['label']:(f"{u['label']} · {datetime.date.fromisoformat(u['date']).day} {Mon(datetime.date.fromisoformat(u['date']).month)}" if u.get('date') else u['label']) for u in ups}
        dates=[datetime.date.fromisoformat(u['date']) for u in ups if u.get('date')]
        last=f' · Last update – {ordn(max(dates).day)} {Mon(max(dates).month)}' if dates else ''
        if rows:
            key=f'<span style="font-weight:800">{len(rows)} adjusted prices this month</span>\n<span>MR modified-release · GR gastro-resistant · SF sugar free</span>'
        else:
            key=f'<span style="font-weight:800">No adjusted prices for {M(m)} yet. This list updates as soon as they come in.</span>'
        src=f'Source: Community Pharmacy Scotland. Adjusted prices apply to {M(m)} {y} only.'
        pink='<div class="ca-pink"><b>How did adjusted prices affect your profit?</b> Your purchasing profit report is out on the 7th. Chat to your Business Manager to go through it.</div>'
        blk=az.page(gs,order,f'{M(m)} {y} adjusted prices',f'Scotland · All adjusted prices A–Z{last}','Update #',key,src,pink,heads=heads,tabs=tabs)
        if not rows:
            i=blk.index('<div class="ca-tools">'); j=blk.index('<div class="ca-pink">')
            blk=blk[:i]+f'<div class="ca-wrap" style="padding:28px 24px;font-size:17px;font-weight:600;">No adjusted prices for {M(m)} yet. This list updates as soon as CPS confirms them.</div>\n'+blk[j:]
            blk=blk.replace(key,'')
        page=wrap_page(blk,'Adjusted prices A–Z (Scotland)')
        open(f'{ROOT}/scotland-{ym}.html','w').write(page)
        if ym==yms[-1]: open(f'{ROOT}/scotland.html','w').write(page)

def outbox(slug,region,subject,preview,html_):
    os.makedirs(f'{ROOT}/emails/outbox',exist_ok=True)
    open(f'{ROOT}/emails/outbox/{slug}.html','w').write(html_)
    json.dump({'id':slug,'region':region,'subject':subject,'preview':preview,'html':f'emails/outbox/{slug}.html'},open(f'{ROOT}/emails/outbox/{slug}.json','w'),ensure_ascii=False)

def main():
    with sync_playwright() as p:
        b=p.chromium.launch(); BROWSER[0]=b; ctx=b.new_context(user_agent='Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/129.0 Safari/537.36')
        pg=ctx.new_page()
        def get(url,wait=None):
            pg.goto(url,wait_until='domcontentloaded',timeout=90000)
            if wait:
                try: pg.wait_for_selector(wait,timeout=60000)
                except Exception: pass
            else: pg.wait_for_timeout(4000)
            return pg.content()
        for name,fn in (('England, Wales & N. Ireland',lambda: ewni_main(get)),('Scotland',lambda: scotland(get))):
            try: fn()
            except Exception as ex:
                WARN.append(f'{name} check failed: {ex}'); traceback.print_exc()
        b.close()
    os.makedirs(f'{ROOT}/out',exist_ok=True)
    json.dump({'updates':NOTIFY,'warnings':WARN},open(f'{ROOT}/out/notify.json','w'),indent=1,ensure_ascii=False)
    print(json.dumps({'updates':[n['title'] for n in NOTIFY],'warnings':WARN},indent=1))
def ewni_main(get):
    feed=html.unescape(get('https://cpe.org.uk/feed/?post_type=our-latest-news'))
    items=[(re.search(r'<title>(.*?)</title>',i,re.S).group(1),re.search(r'<link>(.*?)</link>',i,re.S).group(1).strip(),re.search(r'<pubDate>(.*?)</pubDate>',i).group(1)) for i in re.findall(r'<item>(.*?)</item>',feed,re.S)]
    if not items: WARN.append('Could not read the CPE news feed.')
    page=get('https://cpe.org.uk/funding-and-reimbursement/reimbursement/price-concessions/')
    links=sorted(set(re.findall(r'href="(https://cpe\.org\.uk/our-news/[^"]+)"',page)))
    ewni(get,items,links)
    notices(feed)
NOTICE_WORDS=('price adjustment','reimbursement price','redetermin','price concession','concession price','adjusted price')
def notices(feed):
    """Flag one-off CPE posts about prices (not the numbered updates) so nothing slips past."""
    st=load('ewni',{'months':{},'processed':[],'warned':[]}); seen=set(st.setdefault('notices',[]))
    for it in re.findall(r'<item>(.*?)</item>',feed,re.S):
        t=html.unescape(re.sub(r'<[^>]+>','',re.search(r'<title>(.*?)</title>',it,re.S).group(1))).strip()
        link=re.search(r'<link>(.*?)</link>',it,re.S).group(1).strip()
        if link in seen or classify(link,t): continue
        desc=re.sub(r'<[^>]+>',' ',(re.search(r'<description>(.*?)</description>',it,re.S) or re.search(r'()',it)).group(1))
        if any(w in (t+' '+desc).lower() for w in NOTICE_WORDS):
            WARN.append(f'CPE posted a price notice that isn\'t a numbered update, so nothing was built: [{t}]({link}). Check whether the A–Z needs an amendment.')
            st['notices'].append(link)
    save('ewni',st)
if __name__=='__main__': main()
