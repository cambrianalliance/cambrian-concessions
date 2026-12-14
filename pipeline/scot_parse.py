import re, json
FORMS=[('Oromucosal spray','oromucosal spray'),('Effervescent tabs','effervescent tablets'),('Orodispersible Tabs','orodispersible tablets'),
 ('Dispersible Tabs','dispersible tablets'),('Buccal Tabs','buccal tablets'),('Eye drops','eye drops'),('Eye Drops','eye drops'),('Eye Oint','eye ointment'),
 ('Oral Soln','oral solution'),('Oral Susp','oral suspension'),('Tabs','tablets'),('tabs','tablets'),('Caps','capsules'),('Susp','oral suspension'),
 ('Soln','oral solution'),('Amps','ampoules'),('Pessary','pessary'),('Cream','cream'),('Gel','gel'),('capsules','capsules'),('tablets','tablets')]
MODS={'GR','MR','SF'}
NEW_RE=re.compile(r'\s*\(new\)',re.I)
def is_new(item):
    """CPS marks lines added this month with '(NEW)'."""
    return bool(NEW_RE.search(item))
def parse(item):
    """'Acamprosate GR Tabs 333mg' -> (name, form) e.g. ('Acamprosate','333mg GR tablets')"""
    s=NEW_RE.sub('',item).strip().replace('125mg5ml','125mg/5ml')
    form=None
    for k,v in FORMS:
        m=re.search(r'(?<![A-Za-z])'+re.escape(k)+r'(?![A-Za-z])',s)
        if m: form=v; s=(s[:m.start()]+' '+s[m.end():]); break
    w=s.split()
    strength=[t for t in w if re.search(r'\d',t)]
    mods=[t for t in w if t in MODS]
    name=[t for t in w if t not in strength and t not in mods]
    name=' '.join([name[0]]+[t.lower() for t in name[1:]]) if name else ''
    st=' '.join(strength).replace('0.50%','0.5%')
    f=' '.join(x for x in [st,' '.join(mods),form or ''] if x)
    return name,f
def key(name,form,pack):
    f=re.sub(r'/1(ml|g)\b',r'/\1',form.lower())   # CPS writes 1mg/ml and 1mg/1ml for the same line
    return (re.sub(r'[^a-z0-9]','',name.lower()), re.sub(r'[^a-z0-9.%]','',f), pack.lower().replace(' ',''))
def prev_keys(st,ym):
    """Keys of every line on the previous month's adjusted prices list, or None if we don't hold that month."""
    y,m=map(int,ym.split('-')); pm=f'{y-1}-12' if m==1 else f'{y}-{m-1:02d}'
    mon=st['months'].get(pm)
    if not mon: return None
    out=set()
    for v in mon['published'].values():
        n,f=parse(v['raw']); out.add(key(n,f,v['pack']))
    # Lines on CPS's 1st-of-month list for this month were adjusted prices last month, even though we
    # don't publish that list (it matches the drug tariff), so they aren't new either.
    # (also last month's, in case the list was filed under last month before this month's Part 7 was out)
    for c in st['months'].get(ym,{}).get('carried',[]) + mon.get('carried',[]):
        out.add(tuple(c.split('|')))
    return out
def is_new_line(raw,pack,prev):
    """NEW means not on last month's list. Falls back to CPS's own (NEW) marker if we don't hold last month."""
    if prev is None: return is_new(raw)
    n,f=parse(raw); return key(n,f,pack) not in prev
def page(path):
    out=[]
    for it,pack,p,mv in json.load(open(path)):
        n,f=parse(it); out.append(dict(raw=it,name=n,form=f,pack=pack,pence=int(p),down=mv=='↓'))
    return out
def email(path):
    t=open(path).read()
    prev={}; nov=[]
    # changes: Name \n\n Form · strength · Pack X \n\n ↓ new \n\n down from old
    for m in re.finditer(r'\n([^\n]+)\n\n([^\n·]+) · ([^\n·]+) · Pack ([^\n]+)\n\n[↓↑] (\d+)\n\n(?:down|up) from (\d+)',t):
        nm,fm,st,pk,new,old=m.groups()
        n,f=parse(f'{nm} {fm} {st}'); prev[key(n,f,pk)]=(int(old),int(new))
    sec=t.split('Granted for November only',1)[1].split('Adjusted Prices\n',1)[0] if 'Granted for November only' in t else ''
    for m in re.finditer(r'●\s+(.+?) \(([^)]+)\)',sec):
        n,f=parse(m.group(1)); nov.append(dict(name=n,form=f,pack=m.group(2)))
    return prev,nov
