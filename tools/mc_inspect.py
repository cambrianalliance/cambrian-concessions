import json,os,sys
src=open('tools/mailchimp_draft.py').read(); exec(src.split("for f in sorted(glob.glob")[0])
html=open('emails/template-concessions.html').read()
existing=api('GET','/templates?type=user&count=100&fields=templates.id,templates.name')['templates']
t=[x for x in existing if x['name']=='Concessions update (coded)']
if t: r=api('PATCH',f"/templates/{t[0]['id']}",{'html':html})
else: r=api('POST','/templates',{'name':'Concessions update (coded)','html':html})
json.dump({'template_id':r.get('id'),'name':r.get('name')},open('emails/log/inspect.json','w'),indent=1)
