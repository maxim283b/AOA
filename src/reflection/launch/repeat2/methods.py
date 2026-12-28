"""Fresh Reflexion and GEPA campaigns using pinned upstream controllers."""
import contextlib,fcntl,hashlib,importlib.util,json,os,subprocess,sys,time
from pathlib import Path as P
from types import SimpleNamespace as NS
from unittest.mock import patch
import httpx
base=P(__file__).resolve().parent;archive=base.parent
sys.path.insert(0,str(archive))
import cycles
from gepa.lm import LMOutput
from experiments.autosaddler_reproduction.go_gateway import credential
from quota_policy import subscription_status as quota
read=lambda p:json.loads(p.read_bytes())
tasks=read(archive/'tasks.json');seed=read(archive/'h0.json')['text']
class Hold(BaseException):pass
def put(p,x):
    s=json.dumps(x,ensure_ascii=False,sort_keys=True)
    if p.exists():assert p.read_text()==s,p
    else:p.write_text(s)
def status(b,m,i,stage):
    (base/(b+'-methods-status.json')).write_text(json.dumps(dict(method=m,index=i,stage=stage,time=time.time())))
def guard():
    if any((r/'pause').exists() for r in [base,archive]):raise Hold('paused')
def wait():
    while True:
        guard()
        with httpx.Client(timeout=30) as c:
            try:return quota(c,credential(),None)
            except RuntimeError as e:
                if 'quota guard stopped' not in str(e):raise
        time.sleep(60)
def ask(d,prompt,limit):
    d.mkdir(parents=True,exist_ok=True)
    body=dict(model='glm-5.3',messages=[dict(role='user',content=prompt)],max_tokens=limit,temperature=0,top_p=1,thinking={'type':'disabled'})
    put(d/'input.json',body)
    if not (d/'receipt.json').exists():
        if (d/'started').exists():raise Hold('ambiguous query')
        wait();a=credential()
        with httpx.Client(timeout=420) as c:
            (d/'started').touch(exist_ok=False)
            r=c.post('https://opencode.ai/inference/go/openai/v1/chat/completions',headers={'Authorization':'Bearer '+a['access'],'x-opencode-org-id':a['metadata']['orgID'],'x-opencode-session':'repeat2-'+hashlib.sha256(str(d).encode()).hexdigest()[:22]},json=body)
            (d/'response.raw').write_bytes(r.content)
            if r.status_code!=200:raise Hold('HTTP '+str(r.status_code))
            obj=r.json();choice=obj['choices'][0]
            assert choice['finish_reason'] in ('stop','length')
            put(d/'receipt.json',dict(answer=choice['message']['content'],finish=choice['finish_reason'],usage=obj['usage']))
    return read(d/'receipt.json')
def execute(b,i,m,d,inst,phase):
    wd=d/phase;wd.mkdir(parents=True,exist_ok=True)
    p=wd/'instructions.md'
    if p.exists():assert p.read_text()==inst
    else:p.write_text(inst)
    if not (wd/'result.json').exists():
        if (wd/'started').exists():raise Hold('prior solver needs review')
        wait();(wd/'started').touch(exist_ok=False)
        py=P.home()/('cross-eval-3-20261215' if b=='swe' else 'autoharness-nir')/'.venv-experiment/bin/python'
        env=dict(os.environ,PATH=str(py.parent)+':'+os.environ['PATH'])
        with (wd/'execution.log').open('a') as log:
            rc=subprocess.call([str(py),'-u',str(base/'solve_trial.py'),b,m,str(i),phase],stdout=log,stderr=log,env=env)
        if rc:raise Hold('solver failed')
    r=read(wd/'result.json');assert r['valid_evaluation'] and r['agent_cleanup_verified'] and r['score'] in (0,1) and r['task_id']==tasks[b][i]
    return r
def run(b,i,m):
    d=base/'runs'/b/str(i)/m;d.mkdir(parents=True,exist_ok=True)
    if (d/'done.json').exists():return
    first=execute(b,i,m,d,seed,'first');ev=cycles.evidence(first,b,tasks[b][i]);put(d/'evidence.json',dict(zip(('task','transcript','last','feedback'),ev)))
    if m=='reflexion':
        src=archive/'original21/refsrc';sys.path.insert(0,str(src))
        provider=NS(Completion=NS(create=None))
        with patch.dict(sys.modules,{'openai':provider,'alfworld_trial':NS(run_trial=None)}),contextlib.chdir(src):
            for name in ('utils','main','env_history','generate_reflections'):
                sys.modules.pop(name,None)
            import main as driver,env_history
        records=[];plans=[]
        def trial(log,world,idx,configs,memory,model):
            cfg=configs[0]
            if cfg['is_success']:
                P(log).write_text('')
                return
            inst=seed
            if idx:
                text=env_history._get_base_query(seed,'',cfg['memory'][-3:]);suffix='\nHere is the task:\n';assert text.endswith(suffix);inst=text[:-len(suffix)]
            r=first if idx==0 else execute(b,i,m,d,inst,'revised')
            records.append(r['score']);cfg['is_success']=bool(r['score'])
            q,t,last,f=cycles.evidence(r,b,tasks[b][i]);P(log).write_text('Here is the task: '+q+'\n'+t+'\n'+f)
        def complete(**kw):
            prompt=kw.pop('prompt');assert kw['max_tokens']==256 and kw['temperature']==0
            rec=ask(d/('plan'+str(len(plans))),prompt,256);plans.append(rec);return NS(choices=[NS(text=rec['answer'])])
        with patch.object(driver,'run_trial',trial),patch.object(provider.Completion,'create',complete):
            driver.main(NS(is_resume=False,num_envs=1,start_trial_num=0,num_trials=2,use_memory=True,run_name=str(d/'history'),model='opencode-go/qwen3.7-plus'))
        put(d/'done.json',dict(scores=records,plans=len(plans)))
    else:
        results={seed:first};events={seed:ev};calls=[]
        class Adapter:
            propose_new_texts=None
            def evaluate(self,batch,candidate,capture_traces=False):
                assert list(batch)==[tasks[b][i]]
                inst=candidate['instructions']
                if inst not in results:
                    results[inst]=execute(b,i,m,d,inst,'candidate'+str(len(results)));events[inst]=cycles.evidence(results[inst],b,tasks[b][i])
                score=float(results[inst]['score'])
                return cycles.gepa.EvaluationBatch(outputs=[score],scores=[score],trajectories=[events[inst]] if capture_traces else None)
            def make_reflective_dataset(self,candidate,eval_batch,components_to_update):
                q,t,last,f=eval_batch.trajectories[0];return {'instructions':[{'Inputs':q,'Generated Outputs':t,'Feedback':f}]}
        def proposal(prompt):
            r=ask(d/('proposal'+str(len(calls))),prompt,4096);calls.append(r);return LMOutput(r['answer'],finish_reason=r['finish'])
        result=cycles.gepa.optimize(seed_candidate={'instructions':seed},trainset=[tasks[b][i]],adapter=Adapter(),reflection_lm=proposal,reflection_minibatch_size=1,max_metric_calls=3,seed=46,raise_on_exception=True)
        put(d/'done.json',dict(selected=result.best_candidate,candidates=result.candidates,score=result.best_score,first=first['score'],proposals=len(calls)))
def main(b):
    lock=(archive/(b+'.lock')).open('a');fcntl.flock(lock,fcntl.LOCK_EX)
    expected=len(tasks[b])
    if len(list((base/'runs'/b).glob('*/ace/done.json')))!=expected:raise Hold('ACE campaign not complete')
    seq=([19,2,13,0] if b=='swe' else [4,0,6]);seq+= [i for i in range(expected) if i not in seq]
    for i in seq:
        for m in ('reflexion','gepa'):
            status(b,m,i,'running');run(b,i,m)
    status(b,None,None,'complete')
if __name__=='__main__':main(sys.argv[1])
