"""Native reflection algorithms with OpenCode as the common task executor."""
import json, os, sys, types, subprocess, hashlib, time, shutil, re
from pathlib import Path
from contextlib import contextmanager
import httpx
base=Path(__file__).resolve().parent
src=Path(os.getenv('REFL_SRC',base/'sources'))
home=Path.home()
swe=home/'cross-eval-3-20261215/swe'
sys.path[:0]=[str(src/'ace'),str(src/'gepa/src'),str(swe)]
import ace.core.reflector as reflector
import ace.core.curator as curator
from playbook_utils import get_playbook_stats,update_bullet_counts,get_next_global_id
import gepa
def read(p):return json.loads(p.read_text())
def save(p,v):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_suffix('.tmp')
    tmp.write_text(json.dumps(v,ensure_ascii=False,default=str))
    tmp.replace(p)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()

def evidence(r,bench,task):
    if bench=='swe':
        q=r['interactions'][0]['task_prompt']
        events=[x['event'] for x in r['interactions'] if 'event' in x]
        checks=r['validation_rationale']
    else:
        root=home/'autoharness-nir/swe/third_party/terminal-bench-2'
        q=(root/task/'instruction.md').read_text()
        trial=Path(r['trial_result']).parent
        events=[]
        for line in (trial/'agent/opencode.txt').read_text().splitlines():
            try: obj=json.loads(line)
            except ValueError:
                if line.strip():events.append({'type':'log','text':line})
            else:events.append(obj)
        checks=(trial/'verifier/test-stdout.txt').read_text(errors='replace')
    # Keep all actions, their entire recorded inputs and results, and all agent texts.
    # Do not include hidden reasoning or provider accounting in model input.
    transcript=[];last=''
    for i,e in enumerate(events):
        p=e.get('part',{}); kind=p.get('type',e.get('type'))
        if kind=='tool':
            s=p['state']
            row={'tool':p['tool'],**{k:s[k] for k in ('status','input','output','error','title') if k in s}}
        elif kind in ('text','log'):
            last=p.get('text',e.get('text',''));row={kind:last}
        elif kind in ('reasoning','step-start','step-finish','step_start','step_finish'):continue
        else:row=e
        transcript.append(json.dumps({'event':i,**row},ensure_ascii=False,separators=(',',':')))
    feedback=json.dumps({'official_score':r['score'],'agent_timed_out':r.get('agent_timed_out')})+'\n'+checks
    return q,'\n'.join(transcript),last,feedback

ACE_REFLECTOR_MAX_TOKENS = 8192

def completion_limit(path):
    if path.parent.name == 'ace' and path.name == 'reflector.json':
        return ACE_REFLECTOR_MAX_TOKENS
    return 4096

def ask(path,prompt):
    from experiments.autosaddler_reproduction.go_gateway import credential,quota
    if path.exists():
        a=read(path)
        if a['prompt']!=prompt:raise RuntimeError('different request on resume')
        return a['answer']
    auth=credential()
    headers={'Authorization':'Bearer '+auth['access'],'x-opencode-org-id':auth['metadata']['orgID'],
             'x-opencode-session':'native46-'+sha(str(path))[:22]}
    body={'model':'glm-5.3','messages':[{'role':'user','content':prompt}],'temperature':0,
          'max_tokens':completion_limit(path),'thinking':{'type':'disabled'}}
    save(path.with_suffix('.input.json'),body)
    with httpx.Client(timeout=420) as c:
        quota(c,auth,75)
        resp=c.post('https://opencode.ai/inference/go/openai/v1/chat/completions',headers=headers,json=body)
        if resp.status_code!=200:raise RuntimeError('reflection HTTP '+str(resp.status_code))
        j=resp.json()
    choice=j['choices'][0];ans=choice['message']['content']
    save(path.with_suffix('.receipt.json'),dict(usage=j.get('usage'),finish=choice.get('finish_reason'),answer=ans))
    if not ans or choice.get('finish_reason')!='stop':raise RuntimeError('incomplete reflection')
    save(path,dict(prompt=prompt,answer=ans,model=body['model'],usage=j['usage']))
    return ans

def reflexion(q,t,feedback,call,slot):
    # Use update_memory and the original examples. Bind only its completion transport.
    d=src/'reflexion/alfworld_runs'
    code=(d/'generate_reflections.py').read_text().replace('from utils import get_completion','').replace('./reflexion_few_shot_examples.txt',str(d/'reflexion_few_shot_examples.txt'))
    mod=types.ModuleType('native_reflexion')
    exec(compile(code,'generate_reflections.py','exec'),mod.__dict__)
    log=slot/'experience.txt'
    log.write_text('Here is the task: '+q+'\n'+t+'\n'+feedback)
    # Original parser splits on ALFWorld episode separators. This file contains exactly one episode.
    mod._get_scenario=lambda text:text.removeprefix('Here is the task: ').strip()
    mod.get_completion=call
    config=[dict(is_success=False,skip=False,memory=[])]
    return mod.update_memory(str(log),config)[0]['memory'][0]

def ace_cycle(q,t,last,feedback,book,n,total,call,slot):
    def transport(client,provider,model,prompt,role,**kw):return call(role,prompt),{}
    reflector.timed_llm_call=curator.timed_llm_call=transport
    ref,tags,_=reflector.Reflector(None,'go','glm-5.3',max_tokens=ACE_REFLECTOR_MAX_TOKENS).reflect(q,t,last,None,feedback,book,False,False)
    revised=update_bullet_counts(book,tags)
    updated,_,ops,_=curator.Curator(None,'go','glm-5.3').curate(revised,ref,q,n,total,8192,
        get_playbook_stats(revised),False,False,log_dir=str(slot/'log'),next_global_id=get_next_global_id(revised))
    save(slot/'playbook.json',dict(before=book,tags=tags,operations=ops,after=updated))
    return updated

def gepa_cycle(seed,task,first,ev,solve,call):
    # One training task per independent search. One mutation, strict acceptance.
    # Do not call these training scores validation or generalization estimates.
    results={seed:first}
    class Adapter:
        propose_new_texts=None
        def evaluate(self,batch,candidate,capture_traces=False):
            assert list(batch)==[task]
            inst=candidate['instructions']
            if inst not in results:
                if len(results)>1:raise RuntimeError('unexpected extra mutation')
                results[inst]=solve(inst)
            score=float(results[inst]['score'])
            return gepa.EvaluationBatch(outputs=[score],scores=[score],trajectories=[ev] if capture_traces else None)
        def make_reflective_dataset(self,candidate,eval_batch,components_to_update):
            q,t,last,feedback=eval_batch.trajectories[0]
            return {'instructions':[{'Inputs':q,'Generated Outputs':t,'Feedback':feedback}]}
    result=gepa.optimize(seed_candidate={'instructions':seed},trainset=[task],adapter=Adapter(),
             reflection_lm=call,reflection_minibatch_size=1,max_metric_calls=3,seed=46,raise_on_exception=True)
    return dict(selected=result.best_candidate,candidates=result.candidates,score=result.best_score)
