"""One fresh OpenCode execution. Only the train tasks named in tasks.json are allowed."""
import sys, os, json, shutil, hashlib, tempfile
from pathlib import Path
os.umask(0o077)
base=Path(__file__).resolve().parent
home=Path.home()
bench, method, index, phase=sys.argv[1:]
assert bench in ('swe','tb') and method in ('reflexion','ace','gepa') and phase in ('initial','round1','round2','round3','post')
assert method=='ace' and 0<=int(index)<{'swe':24,'tb':22}[bench]
task=json.loads((base/'tasks.json').read_text())[bench][int(index)]
root=home/('cross-eval-3-20261215' if bench=='swe' else 'autoharness-nir')/'swe'
os.environ['AUTOHARNESS_HOST_LOCK']=str(root/'cloud_vm/host-lock.json')
sys.path[:0]=[str(root),str(root/'third_party/AutoSaddler/src')]
if bench=='swe':
    import epipe_guard
    epipe_guard.install()
from experiments.autosaddler_reproduction.scoped_gateway import target_scope
from quota_policy import Repeat2ScopedGoGateway as ScopedGoGateway
from experiments.autosaddler_reproduction.opencode_runtime import candidate_hash
from experiments.autosaddler_reproduction.source_build import build_candidate
from experiments.autosaddler_reproduction.accounting import UsageLedger
def save(path,x):
    tmp=path.with_suffix('.tmp')
    tmp.write_text(json.dumps(x,ensure_ascii=False,default=str))
    tmp.replace(path)
out=base/'runs'/bench/index/method/phase
out.mkdir(exist_ok=True,parents=True)
if (out/'result.json').exists():sys.exit(0)
assert shutil.disk_usage(base).free>24*1024**3,'disk reserve'
h0=home/'mentor-pilot-20261217/harnesses/H0'
assert candidate_hash(h0)==json.loads((base/'h0.json').read_text())['hash']
instructions=(out/'instructions.md').read_text()
run='repeat2-ace-'+bench+'-'+method+'-'+index+'-'+phase
role='target_search'
model='opencode-go/qwen3.7-plus'
if bench=='swe':
    from experiments.autosaddler_reproduction import context_policy
    import tb_h0
    context_policy._ace_original = context_policy.configure
    context_policy.configure = tb_h0.configure
    from campaign_swe_repeat_20261127 import repeat
    from experiments.autosaddler_reproduction import runner
    from experiments.autosaddler_reproduction.swe_adapter import load_row
    from experiments.autosaddler_reproduction.swe_staged_images import ensure_image
    from autosaddler.v2.core.domain import Case
    assert task in json.loads((root/'improved_v2/manifest.json').read_text())['train']
    ensure_image(task,load_row(task),'fullsource/image-digests.json',allow_pull=True)
else:
    import tb_h0_adapter as terminal_adapter
    assert task in json.loads((root/'campaign_gcp_tb2_glm53_qwen37_20261126/manifest.json').read_text())['train']
with tempfile.TemporaryDirectory(dir=base) as folder:
    candidate=Path(folder)/'agent'
    shutil.copytree(h0,candidate)
    (candidate/'instructions.md').write_text(instructions)
    digest=candidate_hash(candidate)
    build_candidate(candidate)
    attempt=out/('attempt-'+str(1+len(list(out.glob('attempt-*')))))
    attempt.mkdir()
    history=out/'retry-history.json'
    prior_journals=json.loads(history.read_text())['prior_journals'] if history.exists() else ()
    gateway=ScopedGoGateway(attempt/'gateway',allowance_limit=1000,request_limit=80000,
        optimizer_model='glm-5.3',require_context_policy=True,quota_ceiling=None,prior_journals=prior_journals)
    try:
        with gateway:
            if bench=='swe':
                case=Case('swe_bench_pro:'+task,'train',{'benchmark':'swe_bench_pro','task_id':task})
                result=runner.run_case(case,candidate,attempt/'solver',repeat.SETTINGS,run,role)
            else:
                ledger=UsageLedger(attempt/'requests.sqlite')
                with target_scope(run,role,task,digest,benchmark='terminal_bench_2',attempt_id=attempt.name) as token:
                    result=terminal_adapter.run_task(task,candidate,model,attempt/'harbor',ledger,run,role,scoped_token=token)
                result.update(task_id=task,model=model,candidate_hash=digest)
            save(attempt/'raw.json',result)
    finally:
        save(attempt/'accounting.json',gateway.accounting_summary())
    assert result['valid_evaluation'] and result['score'] in (0,1)
    assert result['task_id']==task and result['candidate_hash']==digest
    save(out/'successful-attempt.json',dict(attempt=attempt.name,accounting=str(attempt/'accounting.json')))
    save(out/'result.json',result)
    print(run,task,result['score'],flush=True)
