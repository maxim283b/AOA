"""Persistent queue. Each (train task, method) has its own fresh OpenCode workspace."""
from cycles import *
from ace import ACE
import fcntl,traceback,random
from datetime import datetime, timezone
methods=['reflexion','ace','gepa']
tasks=read(base/'tasks.json')
def order(b):
    front=[19,2,13,0] if b=='swe' else [4,0,6]
    return front+[i for i in range(len(tasks[b])) if i not in front]
def step(b,i,m,book):
    task=tasks[b][i]
    slot=base/'runs'/b/str(i)/m
    done=slot/'done.json'
    if done.exists():return read(done)
    seed=read(base/'h0.json')['text']
    def solve(instructions,phase='revised'):
        wd=slot/phase
        wd.mkdir(exist_ok=True,parents=True)
        path=wd/'instructions.md'
        if path.exists():assert path.read_text()==instructions
        else:path.write_text(instructions)
        if not (wd/'result.json').exists():
            if (base/'pause').exists():raise RuntimeError('paused')
            if len(list(wd.glob('attempt-*/raw.json')))>0:raise RuntimeError('prior result needs review')
            # Only one new solver budget was approved after TB 16 hit the cap.
            if (b,i,m,phase)==('tb',16,'ace','first') and (wd/'attempt-2').exists():
                raise RuntimeError('TB 16 ACE second attempt needs review')
            py=home/('cross-eval-3-20261215' if b=='swe' else 'autoharness-nir')/'.venv-experiment/bin/python'
            env=dict(os.environ)
            if b=='tb':env['PATH']=str(py.parent)+':'+env['PATH']
            with (wd/'execution.log').open('a') as f:
                ret=subprocess.run([str(py),'-u',str(base/'trial.py'),b,m,str(i),phase],stdout=f,stderr=f,env=env)
            if ret.returncode:
                raise RuntimeError('execution failed '+(wd/'execution.log').read_text()[-400:])
        result=read(wd/'result.json')
        assert result['task_id']==task and result['valid_evaluation'] and result['score'] in (0,1)
        return result
    first=solve(seed+('\n'+book if m=='ace' and '[' in book else ''),'first')
    ev=evidence(first,b,task)
    q,t,last,f=ev
    save(slot/'evidence.json',dict(task=q,transcript=t,feedback=f,last=last))
    def call(role,prompt):return ask(slot/(role+'.json'),prompt)
    state=dict(method=m,bench=b,task=task,score=first['score'],reflection=False)
    if m=='ace':
        (slot/'log').mkdir(exist_ok=True)
        after=ace_cycle(q,t,last,f,book,order(b).index(i)+1,len(tasks[b]),call,slot)
        if after!=book and not first['score']:solve(seed+'\n'+after)
        state.update(reflection=True,after=after)
    elif not first['score']:
        if m=='reflexion':
            plan=reflexion(q,t,f,lambda p:call('plan',p),slot)
            solve(seed+'\nPlans from past attempts:\nTrial #0: '+plan)
            state.update(reflection=True)
        else:
            selection=gepa_cycle(seed,task,first,ev,solve,lambda p:call('proposal',p))
            save(slot/'selection.json',selection)
            state.update(reflection=(slot/'proposal.json').exists())
    if (slot/'revised/result.json').exists():state['revised']=read(slot/'revised/result.json')['score']
    if b=='swe' and m=='ace' and order(b).index(i)>order(b).index(12) and (base/'runs/swe/12/ace/incomplete.json').exists():
        state['after_incomplete_ace']=[12]
    state['finished']=time.time()
    save(done,state)
    return state

def main():
    b=sys.argv[1]
    assert len(set(tasks[b]))=={'swe':24,'tb':22}[b]
    lock=(base/(b+'.lock')).open('a')
    fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    def report(**kw):
        record=dict(at=datetime.now(timezone.utc).isoformat(),**kw)
        save(base/(b+'-status.json'),record)
        print(json.dumps(record),flush=True)
    for retry in range(3):
        book=ACE._initialize_empty_playbook(None)
        errors=[]
        incomplete=[]
        for i in order(b):
            for m in (['ace','gepa','reflexion'] if b=='swe' and i==19 else methods):
                slot=base/'runs'/b/str(i)/m
                if m=='ace' and book is None:continue
                if (b,i,m)==('swe',12,'ace') and (slot/'incomplete.json').exists():
                    from ace_failure import verified
                    verified(base,book)
                    incomplete.append(i)
                    continue
                while True:
                    if (base/'pause').exists():
                        report(state='paused')
                        return
                    if (slot/'done.json').exists():
                        if m=='ace':book=read(slot/'done.json')['after']
                        break
                    if (slot/'await-import').exists():
                        report(state='waiting for original attempt',task=i,method=m)
                        time.sleep(60);continue
                    report(state='running',task=i,method=m)
                    try:
                        out=step(b,i,m,book)
                        if m=='ace':book=out['after']
                        report(state='done',task=i,method=m,score=out['score'],after=out.get('revised'))
                        break
                    except Exception as exc:
                        traceback.print_exc()
                        msg=str(exc)
                        if 'quota guard' in msg or 'HTTP 429' in msg or 'HTTP 402' in msg:
                            report(state='quota wait',task=i,method=m)
                            time.sleep(900);continue
                        if 'disk reserve' in msg or 'free-space floor' in msg:
                            report(state='disk reserve',task=i,method=m)
                            raise
                        errors.append([i,m])
                        if m=='ace':book=None
                        report(state='review',task=i,method=m)
                        if len(errors)>=4:raise RuntimeError('repeated errors, queue stopped for review')
                        break
        if not errors:break
        time.sleep(60)
    count=len(list((base/'runs'/b).glob('*/*/done.json')))
    if incomplete and count+len(incomplete)==3*len(tasks[b]):
        report(state='complete_with_failures',completed=count,incomplete_ace=incomplete)
    else:
        report(state='complete' if count==3*len(tasks[b]) else 'review',completed=count)
if __name__=='__main__':main()
