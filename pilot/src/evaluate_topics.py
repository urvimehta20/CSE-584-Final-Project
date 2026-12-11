"""Evaluate fixed routing policies; compare paired retrieval metrics and annotation quality."""
import argparse,json
import numpy as np
import pandas as pd
from config import RESULTS, SEED
from taxonomy import assign_leaves, leaf_to_pillar_membership
from run_followup import _load_data, _units_g, _units_r
from followup_retrieve import run_config
from followup_common import core_folds, paired_cluster_diff

p=argparse.ArgumentParser(); p.add_argument('--labels',default='llm_topics.jsonl'); p.add_argument('--reference',default='ai_reference_topics.csv'); p.add_argument('--sample-only',action='store_true'); a=p.parse_args()
d=_load_data(); tax=d['tax']; ids=tax.leaf_ids; chunks=d['chunks']; pos=d['chunk_pos']
base=assign_leaves(d['leaf_sim'],d['taus'][1]); llm=np.zeros_like(base)
records={}
for line in (RESULTS/a.labels).read_text().splitlines():
    r=json.loads(line); cid=r['chunk_id']
    if cid not in pos or cid in records: raise ValueError('Unknown or duplicate ID: '+cid)
    records[cid]=r
    for t in r['topics']: llm[pos[cid],ids.index(t)]=True
if not a.sample_only and len(records)!=len(chunks): raise ValueError(f'Full corpus labels required: {len(records)}/{len(chunks)}')
methods={'embedding':base,'llm':llm}
# Explicit NONE means no applicable taxonomy topic; blank means unannotated.
hpath=RESULTS/a.reference
classification_rows=[]
if hpath.exists():
    h=pd.read_csv(hpath,keep_default_na=False); h=h[h.verified_leaves.str.strip()!='']; assert h.chunk_id.is_unique
    ix=[]; ref=[]
    for r in h.itertuples(index=False):
        if r.chunk_id not in records: continue
        ix.append(pos[r.chunk_id]); row=np.zeros(len(ids),dtype=bool)
        if r.verified_leaves!='NONE':
            for t in r.verified_leaves.split('|'): row[ids.index(t.strip())]=True
        ref.append(row)
    if ix:
        ref=np.array(ref); corrected=llm.copy(); corrected[ix]=ref; # AI reference is not a human-corrected corpus.
        for name,m in [('embedding',base),('llm',llm)]:
            pred=m[ix]; tp=(pred&ref).sum(); fp=(pred&~ref).sum(); fn=(~pred&ref).sum(); classification_rows.append(dict(method=name,n=len(ix),precision=tp/max(1,tp+fp),recall=tp/max(1,tp+fn),f1=2*tp/max(1,2*tp+fp+fn),exact_match=np.mean((pred==ref).all(axis=1)),reference='AI pseudo-reference, not human ground truth'))
if classification_rows:
    table=pd.DataFrame(classification_rows); table.to_csv(RESULTS/'topic_classification_agreement.csv',index=False); print(table.to_string(index=False))
if a.sample_only:
    if not classification_rows: raise ValueError('No overlapping reference and LLM labels')
    raise SystemExit(0)
# Stress test using LLM predictions as a pseudo-reference, not gold labels.
for rate in (0.1,0.2,0.3):
    for seed in (42,43,44):
        rng=np.random.default_rng(seed); m=llm.copy(); eligible=np.flatnonzero(m.any(axis=1)&(~m).any(axis=1)); chosen=rng.choice(eligible,size=round(rate*len(eligible)),replace=False)
        for i in chosen:
            old=rng.choice(np.flatnonzero(m[i])); new=rng.choice(np.flatnonzero(~m[i])); m[i,old]=False; m[i,new]=True
        methods[f'llm_corrupt_{rate}_{seed}']=m
qs=sorted(d['queries'].loc[d['queries'].set_type=='core','question'].unique()); rows=[]
# Fixed policies, no tuning on test results. Same embeddings/router for every method.
for setting,units in [('R',_units_r(d,qs)),('G',_units_g(d,qs))]:
    for u in units:
        for method,mem in methods.items():
            pillar=leaf_to_pillar_membership(mem,tax)
            for cfg,lam in [('A',1),('B_leaf',1),('B_leaf',2),('B_leaf',3),('B_pillar',1),('B_pillar',2)]:
                if cfg=='A' and method!='embedding': continue
                r=run_config(u['q_emb'],d['chunk_emb'],u['universe'],u['gold'],cfg,mem,pillar,d['mats']['leaf'],d['mats']['pillar'],lam)
                rows.append({'setting':setting,'question':u['question'],'unit_id':u['unit_id'],'method':method,'config':cfg,**{k:v for k,v in r.items() if k not in ('ranked','routed_node_indices','config')}})
f=pd.DataFrame(rows); f.to_csv(RESULTS/'topic_retrieval_metrics.csv',index=False)
metrics=['capped_recall@50','recall@50','miss_rate','selectivity','latency_ms']; keys=['setting','method','config','lambda']; summary=f.groupby(keys)[metrics].mean(); summary.to_csv(RESULTS/'topic_retrieval_summary.csv'); print(summary.to_string())
pairs=f[f.method=='embedding'].merge(f[f.method=='llm'],on=['setting','unit_id','question','config','lambda'],suffixes=('_base','_llm'))
out=[]
for (setting,cfg,lam),g in pairs.groupby(['setting','config','lambda']):
    for metric in metrics:
        out.append({'setting':setting,'config':cfg,'lambda':int(lam),'metric':metric,**paired_cluster_diff(g.question.tolist(),g[metric+'_base'].to_numpy(),g[metric+'_llm'].to_numpy(),average='question' if setting=='G' else 'unit')})
(RESULTS/'topic_paired_diffs.json').write_text(json.dumps(out,indent=2))
