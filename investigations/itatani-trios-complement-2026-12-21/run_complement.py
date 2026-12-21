"""Explore the 14 recurrent trios selected by the published 32-file batch.
Usage: OPENBLAS_NUM_THREADS=1 python run_complement.py Indiv_organoids.zip batch-results.json output_folder --workers 2
Requires numpy, scipy, h5py. Source: Naoya Itatani, Zenodo v1, CC BY 4.0.
"""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import md5, sha256
from itertools import combinations
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy.stats import spearmanr
from itatani_followup import ARCHIVE, N, SEED, bins, circular, extract, index, matrices, moments, rank, shuffle_seconds

BATCH_SHA='0d8f01a97b37deb85efb316249f31c5082be3f2094fefbda40d8c07b718ec071'
LABELS=tuple(range(8)); P,T,IX,I,J,O,MASK=index(LABELS); SQ=np.arange(len(P)); MODE=('active','pc1')
DIST=('total_spikes','eight_channel_hhi','trio_fraction','trio_within_hhi')


def pcs(C,D):
    # Reflections of PC1 are immaterial: fitted coefficients reflect as well.
    s=np.sqrt(np.diag(C)); s[s==0]=1
    keep=s[O]; A=C[O[:,:,None],O[:,None,:]] / (keep[:,:,None]*keep[:,None,:])
    _,w=np.linalg.eigh(A); vector=w[:,:,-1]/keep
    m=np.zeros((8,len(P))); m[O,SQ[:,None]]=vector
    u=C@m; v=D@m
    return [(C,u,np.sum(m*u,axis=0)),(D,v,np.sum(m*v,axis=0))]


def shared(C,D):
    return [(H,H@MASK,np.sum(MASK*(H@MASK),axis=0)) for H in (C,D)]


def active(x,y,A,B,C,D):
    z,w=[(R-R.mean(axis=0))@MASK for R in ((x>0).astype(float),(y>0).astype(float))]
    return [(C,A.T@z,(z*z).sum(axis=0)),(D,B.T@w,(w*w).sum(axis=0))]


def residual(covs):
    _,c,v=covs[0]; bi=np.divide(c[I,SQ],v,out=np.zeros_like(v),where=v>0); bj=np.divide(c[J,SQ],v,out=np.zeros_like(v),where=v>0)
    vals=[]
    for H,c,w in covs:
        u,z=c[I,SQ],c[J,SQ]; v1=H[I,I]-2*bi*u+bi*bi*w; v2=H[J,J]-2*bj*z+bj*bj*w
        vals.append((H[I,J]-bi*z-bj*u+bi*bj*w)/np.sqrt(v1*v2))
    v=np.array(vals); assert np.isfinite(v).all()
    return v


def all_refs(x,y,verify=False):
    A,C=moments(x); B,D=moments(y)
    E=[residual(shared(C,D)),residual(active(x,y,A,B,C,D)),residual(pcs(C,D))]
    if verify:
        for mode,r in zip(('sum',*MODE),E): assert np.allclose(r,matrices(x,y,mode=mode)[1],rtol=0,atol=2e-10),mode
    return [r[:,IX].mean(axis=2) for r in E]


def covar(counts, labels):
    c=np.array(counts,dtype=float); s=c/c.sum(); g=s[list(labels)]
    return dict(total_spikes=int(c.sum()),eight_channel_hhi=float(s@s),trio_fraction=float(g.sum()),
                trio_within_hhi=float((g@g)/(g.sum()**2)))


def qbs(values):
    a=np.asarray(values); return dict(min=float(np.min(a)),median=float(np.median(a)),max=float(np.max(a)))


def dist(scores,value):
    m=int((scores>=value).sum()); return dict(median=float(np.median(scores)),p95=float(np.quantile(scores,.95)),p99=float(np.quantile(scores,.99)),
                                             at_or_above=m,p=(1+m)/(N+1))


def check_file(item):
    r,x,y=item; t=tuple(r['best_discovery']); j=T.index(t)
    orig,*a=all_refs(x,y,True)
    assert int(orig[0].argmax())==int(orig[1].argmax())==j
    assert np.allclose(orig[:,j],r['adaptive_r'],atol=2e-11,rtol=0)
    ks=[int(v[0].argmax()) for v in a]; rng=np.random.Generator(np.random.PCG64([SEED,r['fs'],r['org']]))
    alt={mode:dict(original_group_held_r=float(v[1,j]),original_group_delta=float(v[1,j]-orig[1,j]),
                   original_group_train_rank=rank(v[0],j),original_group_held_rank=rank(v[1],j),
                   ref_winner=T[k],ref_winner_absolute=[r['absolute_ids'][i] for i in T[k]],winner_train_r=float(v[0,k]),winner_held_r=float(v[1,k]),
                   winner_held_rank=rank(v[1],k),winner_is_original=k==j,controls={}) for mode,k,v in zip(MODE,ks,a)}
    for name,fn in [('circular',circular),('within_second',shuffle_seconds)]:
        store=np.empty((N,5))
        for i in range(N):
            u,v=fn(x,rng),fn(y,rng); s,w,z=all_refs(u,v)
            g=int(s[0].argmax()); store[i]=s[1,g],w[1,g],w[1,int(w[0].argmax())],z[1,g],z[1,int(z[0].argmax())]
        got=dist(store[:,0],orig[1,j]); old=r['nulls'][name]['adaptive']; assert got['p']==old['p'] and np.isclose(got['p99'],old['p99'],atol=3e-12,rtol=0)
        for l,mode in enumerate(MODE):
            d=alt[mode]; d['controls'][name]=dict(original_group=dist(store[:,1+2*l],d['original_group_held_r']),
                                                 ref_winner=dist(store[:,2+2*l],d['winner_held_r']))
    for d in alt.values():
        d['original_above_both']=all(v['original_group']['p']<=.01 for v in d['controls'].values())
        d['original_exact_and_above_both']=d['original_above_both'] and d['original_group_train_rank']==d['original_group_held_rank']==1
        d['winner_repeats_and_above_both']=d['winner_held_rank']==1 and all(v['ref_winner']['p']<=.01 for v in d['controls'].values())
    return {k:r[k] for k in ('file','fs','org','source_date_token','adaptive_r')}|dict(relative=t,absolute=[r['absolute_ids'][i] for i in t],
                 sum_nulls={n:r['nulls'][n]['adaptive'] for n in r['nulls']}, train_counts=r['counts_0_200'],held_counts=r['counts_200_400'],
                 train_distribution=covar(r['counts_0_200'],t),held_distribution=covar(r['counts_200_400'],t),references=alt)


def associations(rows):
    def statistic(r,k): return float(spearmanr([u[0] for u in r],[u[1][k] for u in r]).statistic)
    return {k:dict(rho=statistic(rows,k),leave_one_fs_out=qbs([statistic([x for x in rows if x[2]!=g],k) for g in sorted({x[2] for x in rows})])) for k in DIST}


def summarize(R,unseen):
    count=Counter(tuple(r['relative']) for r in R); pairs=Counter(p for r in R for p in combinations(r['relative'],2))
    group=defaultdict(list)
    for r in R: group[r['fs']].append(r)
    comparisons=[]; extended=[]
    for g,values in sorted(group.items()):
        for a,b in combinations(values,2):
            comparisons.append(dict(fs=g,a=a['file'],b=b['file'],exact=a['relative']==b['relative'],overlap=sorted(set(a['relative'])&set(b['relative']))))
        for q in unseen:
            if q['fs']==g and not q['adaptive']:
                for a in values:
                    extended.append(dict(fs=g,selected=a['file'],not_selected=q['file'],not_selected_trio=q['best_discovery'],
                        exact_unscreened_match=tuple(q['best_discovery'])==a['relative'],overlap=sorted(set(a['relative'])&set(q['best_discovery']))))
    refs={}
    for m in MODE:
        rows=[r['references'][m] for r in R]; sums=('original_above_both','original_exact_and_above_both','winner_is_original','winner_repeats_and_above_both')
        refs[m]={k:sum(x[k] for x in rows) for k in sums}|dict(original_delta=qbs([x['original_group_delta'] for x in rows]),
            original_held_r=qbs([x['original_group_held_r'] for x in rows]),winner_same_train_and_held=sum(x['winner_held_rank']==1 for x in rows),
            winner_switch_and_repeats=sum(not x['winner_is_original'] and x['winner_repeats_and_above_both'] for x in rows))
    return dict(records=len(R),distinct_fs=len(group),repeated_exact_trios=[{'trio':t,'n':c} for t,c in sorted(count.items(),key=lambda p:(-p[1],p[0]))],
        positions=[sum(i in r['relative'] for r in R) for i in LABELS],common_pairs=[{'pair':t,'n':c} for t,c in sorted(pairs.items(),key=lambda p:(-p[1],p[0]))],
        same_fs_pairs=comparisons,same_fs_other_unseen=extended,range_held_coactivity=qbs([r['adaptive_r'][1] for r in R]),
        trio_held_spike_fraction=qbs([r['held_distribution']['trio_fraction'] for r in R]),
        association_selected_held=associations([(r['adaptive_r'][1],r['held_distribution'],r['fs']) for r in R]),
        association_selected_train=associations([(r['adaptive_r'][1],r['train_distribution'],r['fs']) for r in R]),
        association_all_new=associations([(r['adaptive_r'][1],covar(r['counts_200_400'],r['best_discovery']),r['fs']) for r in unseen]),references=refs)


def main():
    p=argparse.ArgumentParser(); p.add_argument('archive',type=Path); p.add_argument('batch',type=Path); p.add_argument('out',type=Path); p.add_argument('--workers',type=int,default=2); a=p.parse_args()
    assert md5(a.archive.read_bytes()).hexdigest()==ARCHIVE
    assert sha256(a.batch.read_bytes()).hexdigest()==BATCH_SHA
    new=[x for x in json.loads(a.batch.read_text())['rows'] if not x['anchor']]; selected=[x for x in new if x['adaptive']]
    assert len(new)==30 and len(selected)==14
    with zipfile.ZipFile(a.archive) as z:
        items=[]
        for q in selected:
            b=z.read(q['file']); assert sha256(b).hexdigest()==q['sha256']; ids,d,t=extract(b); assert list(ids)==q['absolute_ids']; x,y=bins(t)
            assert x.sum(axis=0).tolist()==q['counts_0_200'] and y.sum(axis=0).tolist()==q['counts_200_400']; items.append((q,x,y))
    with ProcessPoolExecutor(max_workers=a.workers) as pool: R=list(pool.map(check_file,items))
    s=summarize(R,new); a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'complement-results.json').write_text(json.dumps(dict(input_sha256=BATCH_SHA,archive_md5=ARCHIVE,draws=N,records=R,summary=s),indent=2)+'\n')
    with (a.out/'trio-catalogue.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['file','fs','org','relative_ids','absolute_ids','discovery_mean_r','held_out_mean_r','sum_circular_p','sum_within_second_p','trio_held_spike_fraction','active_original_r','active_original_held_rank','pc1_original_r','pc1_original_held_rank'])
        for r in R:
            w.writerow([r['file'],r['fs'],r['org'],str(r['relative']),str(r['absolute']),*r['adaptive_r'],r['sum_nulls']['circular']['p'],r['sum_nulls']['within_second']['p'],r['held_distribution']['trio_fraction'],
                        *[r['references'][m][k] for m in MODE for k in ('original_group_held_r','original_group_held_rank')]])
    print(json.dumps(s,indent=2))

if __name__=='__main__': main()
