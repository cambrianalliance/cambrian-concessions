"""Email-safe table block (inline styles) + full Mailchimp email shell."""
import html
F="font-family:Inter,Arial,Helvetica,sans-serif;"
FA="font-family:Arial,Helvetica,sans-serif;"
ASSETS='https://cambrianalliance.github.io/cambrian-concessions/assets/email/'
def e(s): return html.escape(s).replace('­','&shy;')
NEWTAG='<span style="background:#ff85b8;color:#1e3958;font-size:10px;font-weight:800;padding:1px 4px;border-radius:3px;">NEW</span>'
def block(groups,title,sub,key_html):
    rows=[]
    for gi,g in enumerate(groups):
        bg='#ffffff' if gi%2==0 else '#e3f1fa'; isnew=all(i.get('new') for i in g['items'])
        for ii,it in enumerate(g['items']):
            bt='border-top:1px solid #d3e5f0;' if ii==0 and gi>0 else ''
            td=f'{F}padding:7px 8px;font-size:14px;line-height:1.35;color:#1e3958;{bt}'
            name=(e(g['name'])+(' '+NEWTAG if isnew else '')) if ii==0 else ''
            was=f'<div style="font-size:11px;font-weight:600;">was {e(it["was"])}</div>' if it.get('was') else ''
            rows.append(f'<tr style="background:{bg};"><td style="{td}font-weight:700;word-break:break-word;">{name}</td><td style="{td}">{e(it["form"]).replace("/","/<wbr>")}</td><td style="{td}text-align:right;">{e(it["pack"])}</td><td style="{td}text-align:right;font-weight:800;white-space:nowrap;">{e(it["price"])}{was}</td></tr>')
    th=f'{F}padding:10px 8px;font-size:13px;font-weight:700;color:#ffffff;text-align:left;'
    return f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#eef2f6;">
<tr><td align="center" style="padding:24px 8px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;">
<tr><td style="{F}padding:8px 20px 16px;color:#1e3958;">
<div style="font-size:28px;line-height:1.15;font-weight:800;letter-spacing:-0.3px;">{e(title)}</div>
<div style="font-size:15px;line-height:1.4;font-weight:700;padding-top:8px;">{e(sub)}</div>
</td></tr>
<tr><td style="padding:0 0 4px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse;background:#ffffff;">
<tr style="background:#1d9bd7;"><th style="{th}" width="30%">Medicine</th><th style="{th}">Strength &amp; form</th><th style="{th}text-align:right;" width="44">Pack</th><th style="{th}text-align:right;" width="64">Price</th></tr>
{''.join(rows)}
</table></td></tr>
<tr><td style="{F}padding:14px 20px 4px;font-size:13px;line-height:1.5;color:#1e3958;font-weight:600;">{key_html}</td></tr>
</table></td></tr></table>'''
SOCIAL=[('linkedin','https://www.linkedin.com/company/cambrian-alliance/','LinkedIn'),('web','https://www.cambrianalliance.co.uk','Website')]
def shell(block_html,intro_html):
    icons=''.join(f'<td style="padding:0 7px;"><a href="{u}" target="_blank"><img src="{ASSETS}icon-{n}.png" width="26" height="26" alt="{a}" style="display:block;border:0;"></a></td>' for n,u,a in SOCIAL)
    return f'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>*|MC:SUBJECT|*</title>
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
    trs=[]
    for gi,r in enumerate(rows):
        bg='#ffffff' if gi%2==0 else '#e3f1fa'; td=f'{F}padding:7px 8px;font-size:14px;line-height:1.35;color:#1e3958;'
        was=f'<div style="font-size:11px;font-weight:600;">was {e(r["was"])}</div>' if r.get('was') else ''
        trs.append(f'<tr style="background:{bg};"><td style="{td}font-weight:700;">{e(r["name"])}</td><td style="{td}">{e(r["form"])}</td><td style="{td}text-align:right;">{e(r["pack"])}</td><td style="{td}text-align:right;font-weight:800;white-space:nowrap;">{e(r["price"])}{was}</td></tr>')
    th=f'{F}padding:10px 8px;font-size:13px;font-weight:700;color:#ffffff;text-align:left;'
    return f'''<table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="background:#eef2f6;">
<tr><td align="center" style="padding:0 8px 24px;">
<table role="presentation" width="600" cellpadding="0" cellspacing="0" border="0" style="width:100%;max-width:600px;">
<tr><td style="{F}padding:4px 20px 12px;color:#1e3958;font-size:20px;line-height:1.2;font-weight:800;letter-spacing:-0.2px;">{e(heading)}</td></tr>
<tr><td><table role="presentation" width="100%" cellpadding="0" cellspacing="0" border="0" style="border-collapse:collapse;background:#ffffff;">
<tr style="background:#1d9bd7;"><th style="{th}" width="30%">Medicine</th><th style="{th}">Strength &amp; form</th><th style="{th}text-align:right;" width="44">Pack</th><th style="{th}text-align:right;" width="64">Price</th></tr>
{''.join(trs)}</table></td></tr>
<tr><td style="{F}padding:12px 20px 4px;font-size:13px;line-height:1.5;color:#1e3958;font-weight:600;">{e(note)}</td></tr>
</table></td></tr></table>'''
