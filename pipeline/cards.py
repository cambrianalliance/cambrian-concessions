"""Build WhatsApp cards (1080x1350) from groups and merge them into one PDF.
groups: [{'name':..,'items':[{'form','pack','price','was','new'}]}]"""
import re, json, os, io, base64
from playwright.sync_api import sync_playwright
from pypdf import PdfWriter, PdfReader
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.dirname(HERE)
T={k:open(f'{HERE}/templates/{k}.dc.html').read() for k in ('first','mid','last')}
BLOBS={'7238194ccea5e7b5262cf7af7a469690':'cambrian-blue.png','370fad503f45892c8d430328a37b75c0':'ecass-blue.png','aa7b7ef2b4c1a6c2efd9e3f146c5fc59':'ecass-white.png','ff1509347f0fb209d068ca3c98c0ed6f':'cambrian-white.png'}
PRICE_OLD='<div style="text-align: right; font-weight: 800">{{row.price}}</div>'
PRICE_NEW='<div style="text-align: right; font-weight: 800; display: flex; flex-direction: column; align-items: flex-end"><span>{{row.price}}</span><sc-if value="{{row.hasWas}}" hint-placeholder-val="{{false}}"><span style="font-size: 16px; font-weight: 600; line-height: 1.2">{{row.was}}</span></sc-if></div>'
def esc(s): return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;')
# Long single-word names (e.g. Phenoxymethylpenicillin) don't fit the name column, so give them a
# soft hyphen at a natural break and let them stack on two lines.
STEMS=('penicillin','hydrochloride','chloride','phosphate','sulfate','sulphate','methyl','ethyl','floxacin','mycin','cillin','triptyline','zepoxide','prazole','azole','dipine','sartan','statin','gliptin','tidine','amine','idone','olol','pril')
def soft(name):
    def fix(w):
        if len(w)<=15 or '\u00ad' in w: return w
        lw=w.lower()
        for st in STEMS:
            i=lw.find(st,4)
            if 4<=i<=len(w)-4: return w[:i]+'\u00ad'+w[i:]
        h=len(w)//2; return w[:h]+'\u00ad'+w[h:]
    return ' '.join(fix(w) for w in name.split(' '))
def static(tpl,title,sub,pill,pag,groups,show_key,pad=8,extra=None,key_text=None):
    s=tpl
    s=re.sub(r'(<h1[^>]*>)[^<]*(</h1>)',lambda m:m.group(1)+esc(title)+m.group(2),s,count=1)
    s=re.sub(r'(<p style="margin: 0; font-size: 26px[^"]*">)[^<]*(</p>)',lambda m:m.group(1)+esc(sub)+m.group(2),s,count=1)
    s=re.sub(r'(white-space: nowrap">)[^<]*(</div>)',lambda m:m.group(1)+esc(pill)+m.group(2),s,count=1)
    s=re.sub(r'(<div style="font-weight: 700">)\d+ of \d+[^<]*(</div>)',lambda m:m.group(1)+esc(pag)+m.group(2),s)
    if key_text:
        s=re.sub(r'(<span style="background: #ff85b8[^>]*>NEW</span>\s*<span>)[^<]*(</span>)',lambda m:m.group(1)+esc(key_text)+m.group(2),s)
    if not show_key:
        s=re.sub(r'<div style="display: flex; align-items: center; gap: 10px">\s*<span[^>]*>NEW</span>\s*<span>[^<]*</span>\s*</div>','<div></div>',s)
    if PRICE_OLD in s: s=s.replace(PRICE_OLD,PRICE_NEW)
    body=s[s.index('<x-dc>')+6:s.index('</x-dc>')]
    m=re.search(r'<sc-for list="\{\{rows\}\}" as="row"[^>]*>(.*?)</sc-for>',body,re.S); row_t=m.group(1)
    row_t=re.sub(r'align-items: center; padding: \d+px 22px','align-items: center; padding: %dpx 22px'%pad,row_t)
    row_t=row_t.replace('display: flex; align-items: center; gap: 10px; letter-spacing: -0.01em','display: flex; flex-wrap: wrap; align-items: center; gap: 4px 10px; letter-spacing: -0.01em')
    row_t=row_t.replace('<span>{{row.name}}</span>','<span style="min-width: 0; overflow-wrap: anywhere; hyphens: manual">{{row.name}}</span>',1)
    def render_rows(groups):
        out=''
        for gi,g in enumerate(groups):
            isnew=all(i.get('new') for i in g['items'])
            for ii,it in enumerate(g['items']):
                r=dict(name=esc(soft(g['name'])) if ii==0 else '',showNew=isnew and ii==0,form=esc(it['form'])+(' <span style="background: #ff85b8; color: #1e3958; font-size: 15px; font-weight: 800; padding: 3px 7px; border-radius: 4px; letter-spacing: 0.02em; margin-left: 6px; white-space: nowrap">NEW</span>' if (it.get('new') and not isnew) else ''),pack=esc(it['pack']),price=esc(it['price']),was=esc('was '+it['was']) if it.get('was') else '',hasWas=bool(it.get('was')),
                       bg='#ffffff' if gi%2==0 else '#e3f1fa',border='1px solid #d3e5f0' if (ii==0 and gi>0) else '0')
                t=re.sub(r'<sc-if value="\{\{row\.(\w+)\}\}"[^>]*>(.*?)</sc-if>',lambda mm: mm.group(2) if r.get(mm.group(1)) else '',row_t,flags=re.S)
                for k,v in r.items(): t=t.replace('{{row.'+k+'}}',str(v))
                out+=t
        return out
    out=render_rows(groups)
    pstart=body.rfind('<div style="margin: 0 48px; background: #ffffff; border-radius: 16px',0,m.start())
    panel_open=body[pstart:body.index('>',pstart)+1]
    head_row=body[body.index('>',pstart)+1:m.start()]
    body=body[:m.start()]+out+body[m.end():]
    if extra:
        i=pstart; depth=0
        for m2 in re.finditer(r'<div\b|</div>',body[pstart:]):
            depth+=1 if m2.group(0)!='</div>' else -1
            if depth==0: i=pstart+m2.end(); break
        add=''
        for heading,xg,note in extra:
            add+=f'<div style="margin: 18px 48px 10px; font-size: 34px; line-height: 1.1; font-weight: 800; letter-spacing: -0.015em">{esc(heading)}</div>'
            add+=panel_open+head_row+render_rows(xg)+'</div>'
            if note: add+=f'<div style="margin: 10px 50px 0; font-size: 19px; line-height: 1.4; font-weight: 500">{esc(note)}</div>'
        body=body[:i]+add+body[i:]
        # make room: tighter spacing on a card that carries an extra box
        body=body.replace('<div style="margin: 56px 48px 0; background: #ffffff','<div style="margin: 18px 48px 0; background: #ffffff',1)
        body=body.replace('padding: 36px 48px 32px','padding: 26px 48px 22px',1)
        body=body.replace('<div style="margin: 12px 48px 0; background: #ff85b8','<div style="margin: 10px 48px 0; background: #ff85b8',1)
        body=body.replace('padding: 18px 26px 18px; border-bottom','padding: 14px 26px 14px; border-bottom',1).replace('padding: 22px 26px 26px','padding: 16px 26px 18px',1).replace('gap: 18px','gap: 12px',1)
        i2=body.index('#ff85b8; border-radius: 12px'); i1=body.rfind('margin: 18px 48px 0; background: #ffffff',0,i2); body=body[:i1]+body[i1:i2].replace('gap: 16px','gap: 11px')+body[i2:]
    body=re.sub(r'<sc-if value="\{\{hasNew\}\}"[^>]*>(.*?)</sc-if>','',body,flags=re.S)
    body=body.replace('<helmet>','').replace('</helmet>','')
    body=re.sub(r'<link[^>]*fonts\.g[^>]*>','',body)
    for k,v in BLOBS.items():
        if '/_blob/'+k in body: body=body.replace('/_blob/'+k,'data:image/png;base64,'+base64.b64encode(open(ROOT+'/assets/logos/'+v,'rb').read()).decode())
    return '<!doctype html><html lang="en"><head><meta charset="utf-8"></head><body style="margin:0">'+body+'</body></html>'
MEASURE="""()=>{const root=[...document.body.children].find(e=>e.tagName=='DIV');const kids=[...root.children];const panel=kids[2];const next=kids[3];
const all=kids.every(k=>k.scrollHeight<=k.clientHeight+3);return all && panel.getBoundingClientRect().bottom <= next.getBoundingClientRect().top-12 && root.scrollHeight<=1350 && document.documentElement.scrollHeight<=1350}"""
def letter(g): return re.sub(r'[^A-Za-z]','',g['name'])[:1].upper()
def build(groups,title,sub,pdf_path,png_dir=None,show_key=True,browser=None,extra=None,key_text=None):
    """Pack groups onto cards so nothing overflows; write one PDF. Returns number of cards."""
    if browser is None:
        with sync_playwright() as p:
            b=p.chromium.launch()
            try: return build(groups,title,sub,pdf_path,png_dir,show_key,b,extra,key_text)
            finally: b.close()
    if True:
        b=browser; pg=b.new_page(viewport={'width':1080,'height':1350})
        def fits(kind,gs):
            ex=[(h,g2,nt) for h,_,g2,nt in extra] if (extra and kind=='last') else None
            pg.set_content(static(T[kind],title,sub,'A – Z','1 of 9 · Scroll for A – Z ↓',gs,show_key,pad=(5 if ex else 8),extra=ex,key_text=key_text)); return pg.evaluate(MEASURE)
        cost=lambda gs: sum(1+(0.5 if it.get('was') else 0)+(0.4 if len(it['form'])>34 else 0) for g in gs for it in g['items'])
        def pack(cap):
            chunks=[]; i=0
            while i<len(groups):
                rest=groups[i:]
                if fits('last',rest) and (cost(rest)<=cap*0.55 or not chunks and cost(rest)<=cap*0.55):
                    chunks.append(('last',rest)); return chunks
                kind='first' if not chunks else 'mid'; cur=[]
                while i<len(groups) and cost(cur+[groups[i]])<=cap and fits(kind,cur+[groups[i]]): cur.append(groups[i]); i+=1
                if not cur: cur=[groups[i]]; i+=1
                chunks.append((kind,cur))
            kind,c=chunks.pop(); moved=[c.pop()]
            if c: chunks.append((kind,c))
            chunks.append(('last',moved)); return chunks
        best=pack(99); n0=len(best)
        total=cost(groups)
        cap=max(4,int(total/max(1,n0-0.45)))
        while cap<99:
            c=pack(cap)
            if len(c)<=n0: best=c; break
            cap+=1
        chunks=best
        n=len(chunks); rng=lambda c:f"{letter(c[0])} – {letter(c[-1])}" if c else ''
        if n==1: chunks[0]=('last',chunks[0][1])
        w=PdfWriter()
        for k,(kind,c) in enumerate(chunks,1):
            if k==1 and kind=='last' and show_key: pass
            nxt=rng(chunks[k][1]) if k<n else ''
            pag=f'{k} of {n} · Scroll for {nxt} ↓' if k<n and nxt else (f'{k} of {n}' if n>1 else '')
            html=static(T[kind],title,sub,rng(c),pag,c,show_key and k==1,pad=(5 if (extra and k==n) else 8),extra=[(h,g2,nt) for h,_,g2,nt in extra] if (extra and k==n) else None,key_text=key_text)
            pg.set_content(html); pg.wait_for_timeout(150)
            if png_dir: os.makedirs(png_dir,exist_ok=True); pg.screenshot(path=f'{png_dir}/card-{k}.png')
            w.append(PdfReader(io.BytesIO(pg.pdf(width='1080px',height='1350px',print_background=True,margin={'top':'0','right':'0','bottom':'0','left':'0'},page_ranges='1'))))
        w.add_metadata({'/Title':f'{title} – {sub}'}); os.makedirs(os.path.dirname(pdf_path),exist_ok=True); w.write(pdf_path)
        pg.close(); return n
