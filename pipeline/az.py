"""Searchable A–Z block (England or Scotland). Ported from the hand-built November page."""
import html
def page(groups, order, title, sub, colname, key_html, src_html, pink_html, heads=None, tabs=None, extra=None, notes=None):
    heads=heads or {}
    e=html.escape
    def _xrows(rows):
        out=[]
        for gi,r in enumerate(rows):
            was=f'<span class="ca-was">was {e(r["was"])}</span>' if r.get('was') else ''
            out.append(f'<tbody class="ca-g{gi%2} ca-x"><tr><th scope="row">{e(r["name"])}</th><td>{e(r["form"])}</td><td class="ca-num">{e(r["pack"])}</td><td class="ca-num ca-price">{e(r["price"])}{was}</td><td class="ca-added">{e(r.get("added",""))}</td></tr></tbody>')
        return ''.join(out)
    extra_html=''.join(f'<h3 class="ca-h3">{e(x["heading"])}</h3><div class="ca-wrap ca-xwrap"><table><colgroup><col class="c-name"><col class="c-form"><col class="c-pack"><col class="c-price"><col class="c-added"></colgroup><thead><tr><th scope="col">Medicine</th><th scope="col">Strength &amp; form</th><th scope="col" class="ca-num">Pack</th><th scope="col" class="ca-num">Price</th><th scope="col">{e(colname)}</th></tr></thead>{_xrows(x["rows"])}</table></div>' for x in (extra or []))
    tabs_html=('<nav class="ca-months" aria-label="Month">'+''.join(f'<a href="{h}" target="_self"'+(' class="on" aria-current="page"' if on else '')+f'>{e(l)}</a>' for l,h,on in tabs)+'</nav>') if tabs else ''
    letters=[]; body=[]
    for gi,g in enumerate(groups):
        L=g['name'][0].upper()
        anchor=''
        if L not in letters:
            letters.append(L); anchor=f' id="ca-conc-{L}"'
        rows=[]
        for ii,r in enumerate(g['items']):
            name=f'<th scope="row" rowspan="{len(g["items"])}">{e(g["name"])}</th>' if ii==0 else ''
            new=' <span class="ca-new">NEW</span>' if r['new'] else ''
            was=f'<span class="ca-was">was {e(r["was"])}</span>' if r['was'] else ''
            added='<span class="ca-ro">Rolled over</span>' if r['ro'] else e(r['added'])
            rows.append(f'<tr>{name}<td>{e(r["form"])}{new}</td><td class="ca-num">{e(r["pack"])}</td><td class="ca-num ca-price">{e(r["price"])}{was}</td><td class="ca-added">{added}</td></tr>')
        body.append(f'<tbody class="ca-g{gi%2} ca-az"{anchor} data-search="{e(g["name"].lower())}">'+''.join(rows)+'</tbody>')
    ubody=[]
    for ui,lab in enumerate(order):
        ug=[]
        for g in groups:
            its=[r for r in g['items'] if r['added']==lab]
            if its: ug.append((g['name'],its))
        if not ug: continue
        n=sum(len(x[1]) for x in ug)
        head=heads.get(lab,lab)
        ubody.append(f'<tbody class="ca-uh ca-u" data-u="{ui}" hidden><tr><th colspan="4" scope="rowgroup">{e(head)} <span>{n} lines</span></th><td class="ca-added"></td></tr></tbody>')
        for gi,(nm,its) in enumerate(ug):
            rows=[]
            for ii,r in enumerate(its):
                name=f'<th scope="row" rowspan="{len(its)}">{e(nm)}</th>' if ii==0 else ''
                new=' <span class="ca-new">NEW</span>' if r['new'] else ''
                was=f'<span class="ca-was">was {e(r["was"])}</span>' if r['was'] else ''
                added='<span class="ca-ro">Rolled over</span>' if r['ro'] else e(r['added'])
                rows.append(f'<tr>{name}<td>{e(r["form"])}{new}</td><td class="ca-num">{e(r["pack"])}</td><td class="ca-num ca-price">{e(r["price"])}{was}</td><td class="ca-added">{added}</td></tr>')
            ubody.append(f'<tbody class="ca-g{gi%2} ca-u ca-ug" data-u="{ui}" data-search="{e(nm.lower())}" hidden>'+''.join(rows)+'</tbody>')
    nav=' '.join(f'<a href="#ca-conc-{l}">{l}</a>' for l in letters)
    total=sum(len(g['items']) for g in groups)
    out=f'''<!-- Cambrian Alliance price concessions A–Z: paste this whole block into your page -->
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@500;600;700;800&display=swap" rel="stylesheet">
    <style>
    .ca-conc{{--blue:#1d9bd7;--navy:#1e3958;--pink:#ff85b8;--tint:#e3f1fa;font-family:Inter,system-ui,sans-serif;color:var(--navy);background:#eef2f6;padding:32px 24px 40px;border-radius:16px;max-width:1040px;margin:0 auto;box-sizing:border-box}}
    .ca-conc *{{box-sizing:border-box}}
    .ca-conc h2{{margin:0 0 10px;font-size:clamp(28px,4vw,40px);line-height:1.1;font-weight:800;letter-spacing:-.015em;color:var(--navy)}}
    .ca-conc .ca-sub{{margin:0 0 22px;font-size:18px;line-height:1.4;font-weight:700}}
    .ca-conc .ca-tools{{display:flex;flex-wrap:wrap;gap:12px 20px;align-items:center;margin-bottom:16px}}
    .ca-conc .ca-search{{flex:1 1 260px;max-width:360px;font:inherit;font-size:16px;font-weight:500;padding:10px 14px;border:1px solid #c9d6e0;border-radius:8px;background:#fff;color:var(--navy)}}
    .ca-conc .ca-search:focus{{outline:2px solid var(--blue);outline-offset:1px}}
    .ca-conc .ca-nav{{display:flex;flex-wrap:wrap;gap:4px}}
    .ca-conc .ca-nav a{{display:inline-block;min-width:30px;padding:5px 0;text-align:center;font-size:15px;font-weight:700;color:var(--navy);text-decoration:none;background:#fff;border-radius:6px}}
    .ca-conc .ca-nav a:hover{{background:var(--blue);color:#fff}}
    .ca-conc .ca-wrap{{background:#fff;border-radius:14px;overflow:auto;box-shadow:0 1px 3px rgba(30,57,88,.08)}}
    .ca-conc col.c-name{{width:22%}}.ca-conc col.c-form{{width:36%}}.ca-conc col.c-pack{{width:11%}}.ca-conc col.c-price{{width:14%}}.ca-conc col.c-added{{width:17%}}
    .ca-conc table{{width:100%;table-layout:fixed;border-collapse:collapse;font-size:16px;line-height:1.35}}
    
    .ca-conc thead th{{position:sticky;top:0;background:var(--blue);color:#fff;font-size:15px;font-weight:700;text-align:left;padding:12px 14px}}
    .ca-conc td,.ca-conc tbody th{{padding:6px 14px;vertical-align:middle;font-weight:500;text-align:left}}
    .ca-conc tbody th{{font-weight:700;letter-spacing:-.01em;overflow-wrap:anywhere;hyphens:auto}}
    .ca-conc tbody+tbody tr:first-child>*{{border-top:1px solid #d3e5f0}}
    .ca-conc .ca-g1{{background:var(--tint)}}
    .ca-conc .ca-num{{text-align:right;white-space:nowrap}}
    .ca-conc thead .ca-num{{text-align:right}}
    .ca-conc .ca-price{{font-weight:800}}
    .ca-conc .ca-was{{display:block;font-size:12px;font-weight:600}}
    .ca-conc .ca-added{{font-size:13px;font-weight:600;white-space:nowrap}}
    .ca-conc .ca-new{{display:inline-block;margin-left:6px;background:var(--pink);color:var(--navy);font-size:11px;font-weight:800;padding:2px 5px;border-radius:4px;letter-spacing:.02em;vertical-align:1px}}
    .ca-conc .ca-ro{{display:inline-block;background:#fff;border:1px solid #8ccbea;padding:1px 7px;border-radius:4px}}
    .ca-conc .ca-sort{{all:unset;cursor:pointer;display:inline-flex;align-items:center;gap:5px;font:inherit;color:inherit;border-radius:4px}}
    .ca-conc thead .ca-sort i{{font-style:normal;opacity:.6;font-size:13px}}
    .ca-conc thead .ca-sort.on i{{opacity:1}}
    .ca-conc thead .ca-sort:hover{{text-decoration:underline;text-underline-offset:3px}}
    .ca-conc .ca-sort:focus-visible{{outline:2px solid #fff;outline-offset:2px}}
    .ca-conc .ca-uh th,.ca-conc .ca-uh td{{background:var(--navy);color:#fff;font-size:15px;font-weight:800;padding:9px 14px;letter-spacing:-.01em}}
    .ca-conc .ca-uh th span{{font-weight:600;opacity:.8;margin-left:8px;font-size:13px}}
    .ca-conc tbody.ca-uh+tbody tr:first-child>*{{border-top:0}}
    .ca-conc .ca-sortm{{display:none;gap:4px}}
    .ca-conc .ca-sortm .ca-sort{{background:#fff;padding:7px 12px;border-radius:6px;font-size:14px;font-weight:700}}
    .ca-conc .ca-sortm .ca-sort.on{{background:var(--blue);color:#fff}}
    .ca-conc .ca-sortm .ca-sort:focus-visible{{outline:2px solid var(--blue)}}
    .ca-conc .ca-empty{{display:none;padding:18px;font-weight:600}}
    .ca-conc .ca-pink{{margin-top:20px;background:var(--pink);border-radius:12px;padding:16px 22px;font-size:17px;line-height:1.45;font-weight:500}}
    .ca-conc .ca-pink b{{font-weight:800}}
    .ca-conc .ca-key{{display:flex;flex-wrap:wrap;gap:8px 24px;margin-top:18px;font-size:15px;font-weight:600;align-items:center}}
    .ca-conc .ca-key span{{display:inline-flex;align-items:center;gap:6px}}
    .ca-conc .ca-src{{margin:12px 0 0;font-size:14px;line-height:1.5;font-weight:500}}
    .ca-conc .ca-months{{display:flex;flex-wrap:wrap;gap:8px;margin:18px 0 16px}}.ca-conc .ca-months a{{background:#fff;color:var(--navy);text-decoration:none;font-weight:700;font-size:15px;padding:9px 16px;border-radius:8px;box-shadow:0 1px 2px rgba(30,57,88,.08)}}.ca-conc .ca-months a:hover{{color:var(--blue)}}.ca-conc .ca-months a.on{{background:var(--blue);color:#fff}}
.ca-conc .ca-h3{{margin:28px 0 12px;font-size:clamp(20px,2.6vw,26px);line-height:1.15;font-weight:800;letter-spacing:-.015em;color:var(--navy)}}
.ca-conc .ca-note{{margin:16px 2px 0;font-size:15px;line-height:1.5;font-weight:600;color:var(--navy)}}
@media (max-width:640px){{.ca-conc{{padding:24px 12px 30px;border-radius:0}}.ca-conc table{{width:100%;table-layout:fixed;font-size:14px}}.ca-conc col.c-name{{width:31%}}.ca-conc col.c-pack{{width:42px}}.ca-conc col.c-price{{width:74px}}.ca-conc col.c-form{{width:auto}}.ca-conc col.c-added,.ca-conc .ca-added,.ca-conc thead th:last-child{{display:none}}.ca-conc td,.ca-conc tbody th,.ca-conc thead th{{padding-left:8px;padding-right:8px}}.ca-conc thead th{{font-size:13px}}.ca-conc .ca-sub{{font-size:16px}}.ca-conc .ca-sortm{{display:flex}}}}
    </style>
    <section class="ca-conc" aria-labelledby="ca-conc-title">
    <h2 id="ca-conc-title">{e(title)}</h2>
    <p class="ca-sub">{e(sub)}</p>
{tabs_html}
    <div class="ca-tools">
    <label style="flex:1 1 260px;max-width:360px;display:flex"><span style="position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)">Search medicines</span><input class="ca-search" type="search" placeholder="Search a medicine…" style="max-width:none"></label>
    <div class="ca-sortm" role="group" aria-label="Sort"><button type="button" class="ca-sort" data-v="az">A–Z</button><button type="button" class="ca-sort" data-v="u">Latest update first</button></div>
    <nav class="ca-nav" aria-label="Jump to letter">{nav}</nav>
    </div>
    <div class="ca-wrap">
    <table>
    <colgroup><col class="c-name"><col class="c-form"><col class="c-pack"><col class="c-price"><col class="c-added"></colgroup>
    <thead><tr><th scope="col" aria-sort="ascending"><button type="button" class="ca-sort" data-v="az">Medicine <i>↓</i></button></th><th scope="col">Strength &amp; form</th><th scope="col" class="ca-num">Pack</th><th scope="col" class="ca-num">Price</th><th scope="col" aria-sort="none"><button type="button" class="ca-sort" data-v="u">{e(colname)} <i>↓</i></button></th></tr></thead>
    {''.join(body)}
    {''.join(ubody)}
    </table>
    <p class="ca-empty">No medicines match that search.</p>
    </div>
    {extra_html}
    {''.join(f'<p class="ca-note">{n}</p>' for n in (notes or []))}
    {pink_html}
    <div class="ca-key">
    {key_html}
    </div>
    <p class="ca-src">{src_html}</p>
    </section>
    <script>
    (function(){{var r=document.currentScript.previousElementSibling,i=r.querySelector('.ca-search'),m=r.querySelector('.ca-empty'),v='az';
    function q(x){{return r.querySelectorAll(x)}}
    function filter(){{var t=i.value.trim().toLowerCase(),n=0,sec={{}};
    q('tbody').forEach(function(b){{if(b.classList.contains('ca-uh')||b.classList.contains('ca-x'))return;var mine=v=='az'?b.classList.contains('ca-az'):b.classList.contains('ca-ug');var s=mine&&(!t||(' '+b.textContent.toLowerCase().replace(/[^a-z0-9.%]+/g,' ')).indexOf(' '+t)>-1);b.hidden=!s;if(s){{n++;if(b.dataset.u)sec[b.dataset.u]=1}}}});
    q('tbody.ca-uh').forEach(function(b){{b.hidden=!(v=='u'&&sec[b.dataset.u])}});m.style.display=n?'none':'block'}}
    function setv(x){{v=x;q('.ca-sort').forEach(function(b){{var on=b.dataset.v==v;b.classList.toggle('on',on);var ic=b.querySelector('i');if(ic)ic.textContent=on?'↓':'↕';b.setAttribute('aria-pressed',on);var th=b.closest('th');if(th)th.setAttribute('aria-sort',on?(v=='az'?'ascending':'descending'):'none')}});filter()}}
    q('.ca-sort').forEach(function(b){{b.addEventListener('click',function(){{setv(b.dataset.v)}})}});
    q('.ca-nav a').forEach(function(a){{a.addEventListener('click',function(){{if(v!='az'||i.value){{i.value='';setv('az')}}}})}});
    i.addEventListener('input',filter);setv('az')}})();
    </script>
    '''
    
    return out
