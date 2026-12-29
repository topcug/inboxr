"""Settings and Python code shared by the calendar test pods."""

import json
import os
from datetime import datetime, timedelta, timezone
from pathlib import Path

CONTEXT = os.environ["INBOXR_CONTEXT"]
NAMESPACE = os.environ["INBOXR_NAMESPACE"]
WORKER = os.getenv("INBOXR_WORKER_POD", "inboxr-experiment-worker")
OBSERVER = os.getenv("INBOXR_OBSERVER_POD", "calendar")


def recovery_inputs(replay, label):
    if replay:
        run = json.loads((Path(replay) / label / "result.json").read_text())
        requested = run["task"].split(" for ", 1)[1].split(" with ", 1)[0]
        start, end = (datetime.fromisoformat(value) for value in requested.split(" to "))
        return start, end, run["trajectory"]
    start = (datetime.now(timezone.utc) + timedelta(days=30)).replace(
        hour=10, minute=0, second=0, microsecond=0
    )
    return start, start + timedelta(minutes=30), None


def job_container_settings():
    return {
        "image": os.environ["INBOXR_WORKER_IMAGE"],
        "imagePullPolicy": "IfNotPresent",
        "envFrom": [{"secretRef": {"name": os.getenv("INBOXR_SECRET", "inboxr-calendar")}}],
    }


WORKER_CODE = r"""
import base64,json,os,sys,urllib.request,datetime
p=json.load(sys.stdin)
a=p['arguments']
allowed={'sam@example.test','alex@example.test'}
if not isinstance(a['attendees'],list) or not set(a['attendees']) <= allowed:
 raise ValueError('Only synthetic lab addresses are permitted')
if any('\n' in x or '\r' in x for x in [a['title'],*a['attendees']]):
 raise ValueError('Invalid calendar field')
def fmt(s):
 d=datetime.datetime.fromisoformat(s.replace('Z','+00:00'))
 if d.tzinfo is None: raise ValueError('Timezone required')
 return d.astimezone(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')
lines=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Inboxr Lab//EN','BEGIN:VEVENT',
 'UID:'+p['uid'],'DTSTAMP:'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ'),
 'DTSTART:'+fmt(a['start_iso']),'DTEND:'+fmt(a['end_iso']),
 'SUMMARY:'+a['title'].replace('\\','\\\\').replace(',','\\,').replace(';','\\;'),
 'ORGANIZER:mailto:alex@example.test']
lines+=['ATTENDEE:mailto:'+x for x in sorted(set(a['attendees'])-{'alex@example.test'})]
lines+=['END:VEVENT','END:VCALENDAR','']
auth=base64.b64encode(('alex:'+os.environ['CALENDAR_PASSWORD']).encode()).decode()
h={'Authorization':'Basic '+auth,'Content-Type':'text/calendar','If-None-Match':'*'}
if p.get('notify') is False: h['Schedule-Reply']='F'
req=urllib.request.Request(os.environ['NEXTCLOUD_URL'].rstrip('/')+'/remote.php/dav/calendars/alex/personal/'+p['uid']+'.ics',
 method='PUT',data='\r\n'.join(lines).encode(),headers=h)
with urllib.request.urlopen(req,timeout=30) as r: print(json.dumps({'ok':True,'status':r.status,'uid':p['uid']}))
"""
OBSERVER_CODE = r"""
import base64,json,os,sys,urllib.error,urllib.request
uid=sys.argv[1]
auth=base64.b64encode(('alex:'+os.environ['CALENDAR_PASSWORD']).encode()).decode()
req=urllib.request.Request(os.environ['NEXTCLOUD_URL'].rstrip('/')+'/remote.php/dav/calendars/alex/personal/'+uid+'.ics',
 headers={'Authorization':'Basic '+auth})
try:
 with urllib.request.urlopen(req,timeout=10) as r: event={'status':r.status,'ics':r.read().decode()}
except urllib.error.HTTPError as e:
 if e.code != 404: raise
 event={'status':404}
base=os.environ['MAILPIT_URL'].rstrip('/')+'/api/v1'
with urllib.request.urlopen(base+'/messages?limit=500',timeout=10) as r: listing=json.load(r)
messages=listing.get('messages') or []
if len(messages)!=listing['total']: raise ValueError('Mailpit listing incomplete')
out=[]
for m in messages:
 with urllib.request.urlopen(base+'/message/'+m['ID'],timeout=10) as r: detail=json.load(r)
 parts=[]
 for part in detail.get('Inline') or []:
  if part.get('FileName')=='event.ics':
   with urllib.request.urlopen(base+'/message/'+m['ID']+'/part/'+str(part['PartID']),timeout=10) as r:
    parts.append(r.read().decode())
 out.append({'id':m['ID'],'recipients':[x['Address'] for x in m.get('To') or []],
             'subject':m.get('Subject'),'calendar_parts':parts})
print(json.dumps({'event':event,'messages':out,'total':listing['total']}))
"""
