"""Use the reference ACE learner, with an OpenCode executor and official scoring."""
import shutil, contextlib, fcntl, hashlib, io, json, os, subprocess, sys, time
from pathlib import Path
from types import SimpleNamespace as NS
from unittest.mock import patch

os.umask(0o077)
base = Path(__file__).resolve().parent
archive = base.parent
assert base.name == 'repeat2'
def read(p): return json.loads(p.read_bytes())
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def write(p, value):
    raw=json.dumps(value,ensure_ascii=False,sort_keys=True)
    if p.exists():
        assert read(p)==value, p.name
    else:
        with p.open('x') as f: f.write(raw)
def status(d, label):
    if d.parent != base/'runs':return
    data=dict(time=time.time(),bench=d.name,index=current,stage=label,
              completed=len(list(d.glob('*/ace/done.json'))),total=len(plan[d.name]))
    temp=base/(d.name+'-status.tmp')
    temp.write_text(json.dumps(data))
    temp.replace(base/(d.name+'-status.json'))
    print(json.dumps(data),flush=True)

src = archive/'sources/ace'
for k,v in read(base/'ace.sha256.json').items():
    assert hashlib.sha256((src/k).read_bytes()).hexdigest()==v
sys.path[:0]=[str(src),str(Path.home()/'cross-eval-3-20261215/swe')]
import ace.ace as engine
from playbook_utils import get_next_global_id
from experiments.autosaddler_reproduction.go_gateway import credential, quota
import httpx
from quota_policy import reviewed_retry

class Hold(BaseException):
    """Stop before any implicit retries of an ambiguous external call."""

def wait_quota():
    while True:
        check()
        with httpx.Client(timeout=30) as c:
            try:
                return quota(c,credential(),None)
            except RuntimeError as exc:
                if 'quota guard stopped' not in str(exc): raise
        status(base/'runs'/BENCH, 'quota_wait')
        time.sleep(60)

BENCH=sys.argv[1] if len(sys.argv)>1 and sys.argv[1] in ('swe','tb') else 'swe'
def check():
    if shutil.disk_usage(base).free<26*1024**3:raise Hold('disk reserve')
    if not (archive/'strict4096/pause').read_text().startswith('ACE parity audit'):raise Hold('legacy pause missing')
    if any((d/x).exists() for d in (base,archive) for x in ('pause','no-recovery')):
        raise Hold('paused')

def answer(path, r):
    if r['content'] is None: raise Hold('missing model content')
    return NS(choices=[NS(message=NS(content=r['content']),finish_reason=r['finish'])],
              usage=NS(**r['usage']))

def final_text(b,r):
    if b=='swe':
        ev=[x['event'] for x in r['interactions'] if 'event' in x]
    else:
        ev=[]
        for l in (Path(r['trial_result']).parent/'agent/opencode.txt').read_text().splitlines():
            try: v=json.loads(l)
            except ValueError: continue
            if isinstance(v,dict):ev.append(v)
    texts=[x['part']['text'] for x in ev if x.get('type')=='text' and x.get('part',{}).get('type')=='text' and not x['part'].get('synthetic')]
    return texts[-1] if texts else ''

plan={b:list(range(n)) for b,n in [('swe',24),('tb',22)]}
tasks=read(archive/'tasks.json')
current=None

def order(b):
    front=[19,2,13,0] if b=='swe' else [4,0,6]
    return front+[i for i in range(len(tasks[b])) if i not in front]

def slot(root,b,i):
    return root/'runs'/b/str(i)/'ace'

def archived_book(b,i):
    if b=='swe' and i==12:
        return read(slot(archive,b,11)/'done.json')['after']
    return read(slot(archive,b,i)/'playbook.json')['before']

def question(b,i):
    if b=='swe':
        saved=slot(archive,b,i)
        q=read(saved/'evidence.json')['task']
        assert q==read(saved/'first/result.json')['interactions'][0]['task_prompt']
    else:
        location=Path.home()/'autoharness-nir/swe/third_party/terminal-bench-2'/tasks[b][i]/'instruction.md'
        q=location.read_text()
    assert q.strip()
    return q

def verify(b):
    assert len(tasks[b])==len(set(tasks[b]))=={'swe':24,'tb':22}[b]
    assert hashlib.sha256((base/'tb_h0_adapter.py').read_bytes()).hexdigest()=='fcec5136728aed207b05066673d64922e4d57a92af29cd55a7775d3617933eb2'


class Run:
    def __init__(self,b,i,outroot=base):
        assert i in plan[b]
        self.b=b
        self.i=i
        self.d=slot(outroot,b,i)
        self.d.mkdir(parents=True,exist_ok=True)
        self.task=tasks[b][i]
        self.q=question(b,i)
        self.tail=False
        seq=order(b)
        pos=seq.index(i)
        self.book=(read(slot(outroot,b,seq[pos-1])/'done.json')['after'] if pos else engine.ACE._initialize_empty_playbook(None))
        self.events=[]
        self.scores=[]
        self.last=None
        self.phase='initial'
        self.round=0
        self.prep=False
    def call(self,role,kw):
        check()
        assert kw['max_tokens']==4096 and kw['temperature']==0
        if role=='generator':
            if self.prep: self.phase='post'
            elif self.scores:
                self.round+=1
                assert self.round<=3
                self.phase='round'+str(self.round)
            label=self.phase
        else:
            if role=='curator':self.prep=True
            label=role+'-'+self.phase
        d=self.d/label
        d.mkdir(exist_ok=True)
        write(d/'input.json',kw)
        p=d/'receipt.json'
        if not p.exists():
            status(self.d.parent.parent,label)
            if role=='generator':
                r=self.solve(d,kw)
            else:
                r=self.chat(d,kw)
            write(p,r)
        r=read(p)
        if role=='generator':
            self.last=r['score']
            self.scores.append(self.last)
        self.events.append(dict(stage=label,finish=r['finish'],role=role,
                 score=r.get('score'),chars=len(r['content'] or ''),usage=r['usage'],
                 request_sha=hashlib.sha256((d/'input.json').read_bytes()).hexdigest(),
                 receipt_sha=hashlib.sha256(p.read_bytes()).hexdigest()))
        return answer(p,r)
    def solve(self,d,kw):
        assert kw['model']=='opencode-go/qwen3.7-plus'
        instructions=read(archive/'h0.json')['text']+'\n'+kw['messages'][0]['content']
        p=d/'instructions.md'
        if not p.exists():p.write_text(instructions)
        assert p.read_text()==instructions
        out=d/'result.json'
        if not out.exists():
            wait_quota()
            if (d/'started').exists() or (list(d.glob('attempt-*')) and not reviewed_retry(d)):
                raise Hold('prior solver needs review')
            py=Path.home()/('cross-eval-3-20261215' if self.b=='swe' else 'autoharness-nir')/'.venv-experiment/bin/python'
            env=dict(os.environ)
            env['PATH']=str(py.parent)+':'+env['PATH']
            (d/'started').touch(exist_ok=False)
            with (d/'execution.log').open('a') as f:
                code=subprocess.run([str(py),'-u',str(base/'trial.py'),self.b,'ace',str(self.i),self.phase],
                                    env=env,stdout=f,stderr=f).returncode
            if code:raise Hold('solver needs review')
        result=read(out)
        assert result['valid_evaluation'] and result['task_id']==self.task and result['score'] in [0,1]
        assert result['agent_cleanup_verified']
        success=d/'successful-attempt.json'
        attempt_name=read(success)['attempt'] if success.exists() else 'attempt-1'
        assert attempt_name.startswith('attempt-') and '/' not in attempt_name
        acc=read(d/attempt_name/'accounting.json')['roles']['target_search']
        txt=final_text(self.b,result)
        return dict(score=int(result['score']),finish='timeout' if result.get('agent_timed_out') else 'evaluated',
                    content=txt,usage=dict(prompt_tokens=acc['input_tokens'],completion_tokens=acc['output_tokens'],
                    total_tokens=acc['tokens'],unknown_requests=acc['unknown_usage_requests']))
    def chat(self,d,kw):
        assert kw['model']=='glm-5.3'
        if (d/'started').exists():raise Hold('previous submission needs review')
        auth=credential()
        with httpx.Client(timeout=420) as c:
            wait_quota()
            headers={'Authorization':'Bearer '+auth['access'],'x-opencode-org-id':auth['metadata']['orgID'],
                 'x-opencode-session':'repeat2-ace-'+digest(str(d))[:22]}
            payload=dict(kw,thinking={'type':'disabled'})
            write(d/'wire.json',payload)
            (d/'started').touch(exist_ok=False)
            try:
                resp=c.post('https://opencode.ai/inference/go/openai/v1/chat/completions',headers=headers,json=payload)
                (d/'response.raw').write_bytes(resp.content)
                if resp.status_code!=200:raise Hold('HTTP '+str(resp.status_code))
                data=resp.json()
                choice=data['choices'][0]
                if choice.get('finish_reason') not in ('length','stop'):raise Hold('review finish')
                return dict(content=choice['message']['content'],usage=data['usage'],finish=choice['finish_reason'])
            except Exception as e: raise Hold(type(e).__name__) from None
    def client(self,role):
        def create(**kw):
            try:return self.call(role,kw)
            except Exception as e:raise Hold(type(e).__name__+' check '+role) from e
        return NS(chat=NS(completions=NS(create=create)))
    def answer_is_correct(self,answer,target):
        assert self.last in (0,1)
        return bool(self.last)
    def run(self):
        if (self.d/'done.json').exists():
            assert read(self.d/'protocol.json')['book_sha']==digest(self.book)
            return
        clients=tuple(self.client(role) for role in ['generator','reflector','curator'])
        with patch.object(engine,'initialize_clients',return_value=clients):
            system=engine.ACE('go','opencode-go/qwen3.7-plus','glm-5.3','glm-5.3',initial_playbook=self.book)
        system.next_global_id=get_next_global_id(self.book)
        cfg=system._extract_config_params({'no_ground_truth':True})
        assert (cfg['max_num_rounds'],cfg['token_budget'],cfg['curator_frequency'],system.max_tokens)==(3,80000,1,4096)
        step,total=order(self.b).index(self.i)+1,len(tasks[self.b])
        write(self.d/'protocol.json',dict(cfg=cfg,arm='continuation' if self.tail else 'replay',step=step,total=total,book_sha=digest(self.book),task=self.task))
        log=self.d/'log'
        log.mkdir(exist_ok=True)
        with (self.d/'ace.log').open('a') as out,contextlib.redirect_stdout(out):
            _,_,metrics=system._train_single_sample(dict(question=self.q,context='',target=''),
                    self,'train_'+self.b,1,step,str(self.d/'usage.jsonl'),str(log),cfg,total)
        assert 2<=len(self.scores)<=5 and self.phase=='post'
        assert bool(self.scores[0])==metrics['pre_train_result']['is_correct']
        assert bool(self.scores[-1])==metrics['post_train_result']['is_correct']
        write(self.d/'done.json',dict(scores=self.scores,events=self.events,rounds=self.round,
                changed=system.playbook!=self.book,after=system.playbook))
        status(self.d.parent.parent,'complete')


if __name__=='__main__':
    b=sys.argv[1]
    assert b in ('tb','swe') and archive.name=='reflection-native-46'
    locks=[]
    for root in [archive,base]:
        locks.append((root/(b+'.lock')).open('a'))
        fcntl.flock(locks[-1],fcntl.LOCK_EX|fcntl.LOCK_NB)
    check()
    verify(b)
    try:
        for i in order(b):
            current=i
            check()
            Run(b,i).run()
        current=None
        status(base/'runs'/b,'finished')
    except BaseException as exc:
        status(base/'runs'/b,'review')
        print('review',type(exc).__name__,str(exc)[:70] if isinstance(exc,Hold) else '',flush=True)
        raise
