"""Email-safe table block (inline styles) + full Mailchimp email shell."""
import html
F="font-family:Inter,Arial,Helvetica,sans-serif;"
R=12
FA="font-family:Inter,Arial,Helvetica,sans-serif;"
ASSETS='https://cambrianalliance.github.io/cambrian-concessions/assets/email/'
def e(s): return html.escape(s).replace('­','&shy;')
NEWTAG='<span style="background:#ff85b8;color:#1e3958;font-size:10px;font-weight:800;padding:1px 4px;border-radius:3px;">NEW</span>'
def _round(rows_html_list,header_html):
    return rows_html_list
def table(head_cells,rows):
    """head_cells: list of (label, extra_style); rows: list of (bg, [ (html, style) ])"""
    n=len(head_cells); th=f'{F}padding:10px 10px;font-size:13px;font-weight:700;color:#ffffff;text-align:left;background:#1d9bd7;'
    hs=[]
    for i,(lab,st) in enumerate(head_cells):
        rad=(f'border-top-left-radius:{R}px;' if i==0 else '')+(f'border-top-right-radius:{R}px;' if i==n-1 else '')
        hs.append(f'<th style="{th}{st}{rad}">{lab}</th>')
    body=[]
    for ri,(bg,cells) in enumerate(rows):
        last=ri==len(rows)-1; tds=[]
        for i,(h,st) in enumerate(cells):
            rad=((f'border-bottom-left-radius:{R}px;' if i==0 else '')+(f'border-bottom-right-radius:{R}px;' if i==n-1 else '')) if last else ''
            tds.append(f'<td style="{st}background:{bg};{rad}">{h}</td>')
        body.append('<tr>'+''.join(tds)+'</tr>')
    return f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:separate;border-spacing:0;border-radius:{R}px;background:#ffffff;"><tr>{"".join(hs)}</tr>{"".join(body)}</table>'
HEAD=[('Medicine','width:30%;'),('Strength &amp; form',''),('Pack','text-align:right;width:44px;'),('Price','text-align:right;width:70px;')]
def block(groups,title,sub,key_html):
    rows=[]
    for gi,g in enumerate(groups):
        bg='#ffffff' if gi%2==0 else '#e3f1fa'; isnew=all(i.get('new') for i in g['items'])
        for ii,it in enumerate(g['items']):
            bt='border-top:1px solid #d3e5f0;' if ii==0 and gi>0 else ''
            td=f'{F}padding:7px 10px;font-size:14px;line-height:1.35;color:#1e3958;{bt}'
            name=(e(g['name'])+(' '+NEWTAG if isnew else '')) if ii==0 else ''
            was=f'<div style="font-size:11px;font-weight:600;">was {e(it["was"])}</div>' if it.get('was') else ''
            rows.append((bg,[(name,td+'font-weight:700;word-break:break-word;'),(e(it['form']).replace('/','/<wbr>')+((' '+NEWTAG) if (it.get('new') and not isnew) else ''),td),(e(it['pack']),td+'text-align:right;'),(e(it['price'])+was,td+'text-align:right;font-weight:800;white-space:nowrap;')]))
    return f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#eef2f6;">
<tr><td class="pad" style="padding:26px 18px 22px;">
<div style="{F}font-size:28px;line-height:1.15;font-weight:800;letter-spacing:-0.3px;color:#1e3958;">{e(title)}</div>
<div style="{F}font-size:15px;line-height:1.4;font-weight:700;padding:8px 0 16px;color:#1e3958;">{e(sub)}</div>
{table(HEAD,rows)}
<div style="{F}padding:14px 0 0;font-size:13px;line-height:1.5;color:#1e3958;font-weight:600;">{key_html}</div>
</td></tr></table>'''
SOCIAL=[('linkedin','https://www.linkedin.com/company/cambrian-alliance/','LinkedIn'),('web','https://www.cambrianalliance.co.uk','Website')]
def shell(block_html,intro_html):
    icons=''.join(f'<td style="padding:0 7px;"><a href="{u}" target="_blank"><img src="{ASSETS}icon-{n}.png" width="26" height="26" alt="{a}" style="display:block;border:0;"></a></td>' for n,u,a in SOCIAL)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>*|MC:SUBJECT|*</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;800&amp;display=swap" rel="stylesheet">
<style>@media (max-width:620px){{.wrap{{width:100%!important}}.pad{{padding-left:16px!important;padding-right:16px!important}}}}</style></head>
<body style="margin:0;padding:0;background:#ffffff;">
<div style="display:none;max-height:0;overflow:hidden;">*|MC_PREVIEW_TEXT|*</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#ffffff;"><tr><td align="center">
<table role="presentation" class="wrap" width="600" cellpadding="0" cellspacing="0" border="0" style="width:600px;max-width:600px;">
<tr><td class="pad" style="{FA}padding:12px 16px;font-size:11px;color:#1e3958;text-align:center;">Add <a href="mailto:helpdesk@cambrianalliance.co.uk" style="color:#1d9bd7;">helpdesk@cambrianalliance.co.uk</a> to your address book</td></tr>
<tr><td><img src="{ASSETS}email-header.png" width="600" alt="Cambrian Alliance Group | e-CASS. Transparency, Flexibility, Control" style="display:block;width:100%;max-width:600px;height:auto;border:0;"></td></tr>
<tr><td class="pad" style="{FA}padding:32px 18px 0;font-size:14px;line-height:1.6;color:#1e3958;">
<p style="margin:0 0 16px;font-weight:700;">Dear *|FNAME|*,</p>
<p style="margin:0 0 20px;">{intro_html}</p>
</td></tr>
<tr><td style="padding:0;">{block_html}</td></tr>
<!-- footer banner slot -->
<tr><td class="pad" style="{FA}padding:24px 18px 40px;font-size:14px;line-height:1.6;color:#1e3958;">
<p style="margin:0 0 16px;">If you need any help with this or want to speak to our Account Services Team, please message us on WhatsApp, use Live Chat, email <a href="mailto:helpdesk@cambrianalliance.co.uk" style="color:#1e3958;">helpdesk@cambrianalliance.co.uk</a> or call 02920 782 950.</p>
<p style="margin:0;">Kind regards,<br><b>Cambrian Alliance Group</b></p>
</td></tr>
</table></td></tr>
<tr><td align="center" style="background:#1e3958;padding:36px 16px 44px;">
<table role="presentation" cellpadding="0" cellspacing="0" border="0"><tr>{icons}</tr></table>
<table role="presentation" class="wrap" width="560" cellpadding="0" cellspacing="0" border="0" style="width:560px;max-width:100%;"><tr><td style="border-top:1px solid #8ca3bd;font-size:0;line-height:0;padding-top:24px;">&nbsp;</td></tr>
<tr><td style="{FA}font-size:12px;line-height:1.8;color:#ffffff;text-align:center;">
<a href="*|ARCHIVE|*" style="color:#ffffff;font-weight:700;">View this email in your browser</a><br><br>
<b>Company Number: 04035966</b><br><br>
Want to change how you receive these emails?<br>You can <a href="*|UPDATE_PROFILE|*" style="color:#ffffff;">update your preferences</a> or <a href="*|UNSUB|*" style="color:#ffffff;">unsubscribe from this list</a>.
</td></tr></table>
</td></tr></table>
</body></html>'''

def amended_block(heading,rows,note):
    """Smaller extra box (e.g. an amended price from last month) in the same table style, with a short note under it."""
    rr=[]
    for gi,r in enumerate(rows):
        bg='#ffffff' if gi%2==0 else '#e3f1fa'; td=f'{F}padding:7px 10px;font-size:14px;line-height:1.35;color:#1e3958;'
        was=f'<div style="font-size:11px;font-weight:600;">was {e(r["was"])}</div>' if r.get('was') else ''
        rr.append((bg,[(e(r['name']),td+'font-weight:700;'),(e(r['form']),td),(e(r['pack']),td+'text-align:right;'),(e(r['price'])+was,td+'text-align:right;font-weight:800;white-space:nowrap;')]))
    return f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#eef2f6;">
<tr><td class="pad" style="padding:0 18px 24px;">
<div style="{F}font-size:20px;line-height:1.2;font-weight:800;letter-spacing:-0.2px;color:#1e3958;padding:0 0 12px;">{e(heading)}</div>
{table(HEAD,rr)}
<div style="{F}padding:12px 0 0;font-size:14px;line-height:1.6;color:#1e3958;">{e(note)}</div>
</td></tr></table>'''
