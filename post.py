"""Posts due items from plan.json to Threads. GitHub runs it.
--dry shows what is due without posting. --left says whether the plan still has posts to come.
Late by over 3 hours = skipped. Compares with posts already on the profile, so nothing goes out twice.
"image" = a file in photos/. "reply" = text (the product link) sent as the first reply. "thread" = several texts, each sent under the one before."""
import datetime as D,json,os,sys,time,urllib.error,urllib.parse,urllib.request
from pathlib import Path
ACCOUNT='bolehbelimy'      # refuses to post with any other account's token
API='https://graph.threads.net/v1.0/';WAIT=35;LATE=D.timedelta(hours=3);H=Path(__file__).resolve().parent
class Fail(Exception):pass
def call(path,post=False,**q):
    q['access_token']=os.environ['THREADS_TOKEN'].strip();b=urllib.parse.urlencode(q)
    try:
        with urllib.request.urlopen(API+path+('' if post else '?'+b),b.encode() if post else None,timeout=60) as r:return json.load(r)
    except urllib.error.HTTPError as e:raise Fail(f'Threads error {e.code}: {e.read().decode()[:400]}')
    except Exception as e:raise Fail(f'No clear answer from Threads ({type(e).__name__})')
def plan():return json.loads((H/'plan.json').read_text(encoding='utf8'))
def at(p):return D.datetime.fromisoformat(p['at'])
def prepare(uid,text,**x):
    c=call(f'{uid}/threads',True,**{'media_type':'TEXT','text':text,**x})['id'];time.sleep(WAIT);return c
def publish(uid,c):return call(f'{uid}/threads_publish',True,creation_id=c)['id']
def send(uid,p):
    x={}
    if p.get('image'):x={'media_type':'IMAGE','image_url':f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY')}/main/photos/{p['image']}"}
    try:c=prepare(uid,p['text'],**x)
    except Fail as e:
        if not x:raise
        print('photo not accepted, posting text only:',e);c=prepare(uid,p['text'])
    i=publish(uid,c);print('posted',p['at'],i,flush=True)
    for r in ([p['reply']] if p.get('reply') else [])+p.get('thread',[]):
        for n in range(3):                 # only the preparing step is repeated, so a reply is never sent twice
            try:c=prepare(uid,r,reply_to_id=i);break
            except Fail as e:
                if n==2:raise Fail(f"LINK REPLY MISSING under {p['at']}, add it by hand: {r} ({e})")
        try:i=publish(uid,c);print('replied',i,flush=True)
        except Fail as e:raise Fail(f"CHECK THE LINK REPLY under {p['at']}: {r} ({e})")
def main(now=None):
    now=now or D.datetime.now(D.timezone(D.timedelta(hours=8))).replace(tzinfo=None)
    if '--left' in sys.argv:sys.exit(0 if now<=max(map(at,plan()))+LATE else 1)
    items=[p for p in plan() if D.timedelta(0)<=now-at(p)<=LATE]
    if '--dry' in sys.argv:print(now,*items,sep='\n');return
    manual=os.environ.get('GITHUB_EVENT_NAME') in ('workflow_dispatch','push')
    if not items and not manual:print('nothing due');return
    me=call('me',fields='id,username')
    if me['username'].lower()!=ACCOUNT:raise Fail(f"Wrong account: this token is for @{me['username']}, expected @{ACCOUNT}. Nothing posted.")
    if manual:print('token works for @'+me['username'])
    if not items:print('nothing due');return
    norm=lambda s:' '.join((s or '').split())
    done={norm(p.get('text')) for p in call('me/threads',fields='id,text',limit=50)['data']}
    items=[p for p in items if norm(p['text']) not in done]
    if not items:print('already posted');return
    for p in items[:2]:send(me['id'],p)    # at most two a run, so a late start is never a burst
if __name__=='__main__':
    try:main()
    except Fail as e:sys.exit(str(e))
