import concurrent.futures, json, urllib.request, datetime, time
repos=["langfuse/langfuse","mlflow/mlflow","promptfoo/promptfoo","confident-ai/deepeval","explodinggradients/ragas","comet-ml/opik","UKGovernmentBEIS/inspect_ai","guardrails-ai/guardrails","leanprover/lean4","dafny-lang/dafny","Z3Prover/z3","cvc5/cvc5","rocq-prover/rocq","verus-lang/verus","model-checking/kani","diffblue/cbmc","sigstore/cosign","in-toto/in-toto","slsa-framework/slsa","slsa-framework/slsa-github-generator","microsoft/pyright","pytest-dev/pytest","hypothesisWorks/hypothesis","great-expectations/great_expectations","pandera-dev/pandera","openai/evals","huggingface/evaluate","EleutherAI/lm-evaluation-harness","microsoft/promptflow","truera/trulens","wandb/weave","chainguard-dev/apko","iterative/dvc","nvidia/garak"]
def get(repo):
    try:
        req=urllib.request.Request('https://api.github.com/repos/'+repo,headers={'Accept':'application/vnd.github+json','User-Agent':'ASTRA-PROOF-research'})
        with urllib.request.urlopen(req,timeout=12) as res: d=json.load(res)
        return {k:d.get(k) for k in ('full_name','html_url','description','stargazers_count','forks_count','open_issues_count','pushed_at','created_at','license','archived','language')}
    except Exception as e:return {'full_name':repo,'error':str(e)}
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool: rows=list(pool.map(get,repos))
with open('docs/competitors.json','w') as f:json.dump({'checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'source':'GitHub public repository API; single snapshot, not growth or active contributor data','repositories':rows},f,indent=2)
print('fetched',sum('error' not in x for x in rows),'of',len(rows))
for x in rows: print(x['full_name'], x.get('stargazers_count'),x.get('forks_count'),x.get('error',''))
