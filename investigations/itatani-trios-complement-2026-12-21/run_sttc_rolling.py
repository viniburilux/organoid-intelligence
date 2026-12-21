"""STTC and rolling signed pair maps for the published Itatani batch.
Usage: OPENBLAS_NUM_THREADS=1 python run_sttc_rolling.py Indiv_organoids.zip batch-results.json results --workers 2
Requires numpy, scipy, h5py. Source: Naoya Itatani, Zenodo v1, CC BY 4.0.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import csv
from hashlib import md5,sha256
from itertools import combinations
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy.stats import spearmanr
from itatani_followup import ARCHIVE,N,SEED,bins,extract,index

BATCH_SHA='0d8f01a97b37deb85efb316249f31c5082be3f2094fefbda40d8c07b718ec071'
IDS=tuple(range(8)); PAIRS,TRIOS,MEM,*_=index(IDS)


def crop(times,a,b):
    return [v[np.searchsorted(v,a):np.searchsorted(v,b)]-a for v in times]


def tile(t,delta,D):
    if not len(t): return 0.0
    z=2*delta+np.minimum(np.diff(t),2*delta).sum()-max(0.,delta-t[0])-max(0.,t[-1]+delta-D)
    return min(1.,max(0.,float(z/D)))


def nearest(x,y,delta):
    i=np.searchsorted(y,x)
    forward=np.abs(x-y[np.minimum(i,len(y)-1)])
    backward=np.abs(x-y[np.maximum(i-1,0)])
    return np.mean(np.minimum(forward,backward)<=delta+1e-12)


def sttc_pair(x,y,tx,ty,dt):
    if not len(x) or not len(y): return np.nan
    p=nearest(x,y,dt); q=nearest(y,x,dt)
    u=1-p*ty; v=1-q*tx
    return .5*((p-ty)/u if u else 1)+.5*((q-tx)/v if v else 1)


def sttc(times,dt,D):
    coverage=[tile(t,dt,D) for t in times]
    return np.array([sttc_pair(times[i],times[j],coverage[i],coverage[j],dt) for i,j in combinations(range(len(times)),2)])


def compare(x,y,kind='pearson'):
    a,b=np.asarray(x,dtype=float),np.asarray(y,dtype=float); good=np.isfinite(a)&np.isfinite(b); n=int(good.sum()); a,b=a[good],b[good]
    if n<3 or np.ptp(a)==0 or np.ptp(b)==0:return None
    return float(np.corrcoef(a,b)[0,1] if kind=='pearson' else spearmanr(a,b).statistic)


def ids_of(t): return [int(p) for p in t]


def info(map_, focus):
    trio=np.asarray(map_,dtype=float)[MEM].mean(axis=1); idx=TRIOS.index(tuple(focus)); valid=np.flatnonzero(np.isfinite(trio));
    ordered=valid[np.argsort(-trio[valid],kind='stable')]
    if not len(ordered):return dict(score=None,rank=None,best=None,complete_trios=0)
    return dict(score=float(trio[idx]) if np.isfinite(trio[idx]) else None,rank=list(ordered).index(idx)+1 if idx in ordered else None,
                best=ids_of(TRIOS[int(ordered[0])]),complete_trios=len(ordered))


def simple_map(err,has):
    v=np.zeros(len(PAIRS)) * np.nan
    for z,(i,j) in enumerate(PAIRS):
        x,y=err[z].T
        if has[i] and has[j] and np.ptp(x)>0 and np.ptp(y)>0:v[z]=np.corrcoef(x,y)[0,1]
    return v


def fitonce(X):
    y=X[:4000]; hide=[]; coefs=[]
    for i,j in PAIRS:
        other=[k for k in IDS if k not in (i,j)]
        D=np.column_stack([np.ones(len(y)),y[:,other].sum(axis=1)])
        beta=np.linalg.lstsq(D,y[:,[i,j]],rcond=None)[0]
        hide.append(other); coefs.append(beta)
    return hide,coefs


def adjust(X,params):
    hide,coefs=params
    return [X[:,[i,j]]-np.column_stack([np.ones(len(X)),X[:,other].sum(axis=1)])@beta
            for (i,j),other,beta in zip(PAIRS,hide,coefs)]


def control(times,obs,fs,org):
    rng=np.random.Generator(np.random.PCG64([SEED,fs,org,2])); S={}
    edges=np.arange(4001)/20
    pre=[]
    for x in times:
        b=np.searchsorted(edges,x,'right')-1; pre.append((b//20,b%20,x-edges[b]))
    for key in ('circular','within_second'):
        vals=[]
        for k in range(N):
            if key=='circular':
                offset=rng.integers(20,3981,len(times))/20
                shifted=[np.sort(np.remainder(v+h,200.)) for v,h in zip(times,offset)]
            else:
                slots=rng.permuted(np.broadcast_to(np.arange(20)[None,:,None],(200,20,len(times))),axis=1)
                shifted=[np.sort(sec+slots[sec,sl,ch]/20+intra) for ch,(sec,sl,intra) in enumerate(pre)]
            vals.append(float(sttc(shifted,.020,200).mean()))
        n=int(np.count_nonzero(np.asarray(vals)>=obs)); S[key]=dict(p=(1+n)/(N+1),p99=float(np.quantile(vals,.99)),at_or_above=n)
    return S


def clean(x):return [float(a) if np.isfinite(a) else None for a in x]


def process(item):
    r,t=item; x,y=bins(t); X=np.vstack([x,y]); model=fitonce(X); g=tuple(r['best_discovery']); c=np.array(r['adjusted']); observed=[]
    for k,A in enumerate((x,y)):
        assert np.allclose(simple_map(adjust(A,model),A.sum(axis=0)>0),c[k],atol=2e-12,rtol=0)
        q=crop(t,200*k,200*(k+1)); observed.append(sttc(q,.02,200))
    held=crop(t,200,400); obs=np.array(observed); wins=[info(s,g) for s in obs]
    comparison={f'held_{ms}ms':info(sttc(held,ms/1000,200),g) for ms in (10,50)}
    named=r['anchor'] or r['adaptive'] or r['file']=='fs426-org0.mat'; ctl=control([held[i] for i in g],wins[1]['score'],r['fs'],r['org']) if named else None
    mov=[]; previous=None
    for s in range(0,301,50):
        part=X[20*s:20*(s+100)]; A=simple_map(adjust(part,model),part.sum(axis=0)>0); B=sttc(crop(t,s,s+100),.02,100)
        a=info(A,g); b=info(B,g)
        mov.append(dict(start=s,end=s+100,part='discovery' if s<150 else ('crosses_split' if s==150 else 'reserved'),
                        count_map=clean(A),sttc_map=clean(B),count=a,sttc=b,
                        count_vs_discovery=compare(A,c[0]),sttc_vs_discovery=compare(B,obs[0]),
                        count_vs_previous=compare(A,previous[0]) if previous is not None else None,
                        sttc_vs_previous=compare(B,previous[1]) if previous is not None else None,
                        missing_count=int((~np.isfinite(A)).sum()),missing_sttc=int((~np.isfinite(B)).sum())))
        previous=A,B
    return {k:r[k] for k in ('file','fs','org','anchor','adaptive','primary')}|dict(count_selected=g,count_held_r=r['adaptive_r'][1],count_map_agreement=r['map_adjusted'],
        sttc_maps=[clean(o) for o in obs],sttc_trio=wins,sttc_dx=comparison,sttc_controls=ctl,
        sttc_controls_pass=all(q['p']<=.01 for q in ctl.values()) if ctl else None,sttc_map_agreement=compare(*obs),
        sttc_count_held_pearson=compare(c[1],obs[1]),sttc_count_held_spearman=compare(c[1],obs[1],'spearman'),
        sttc_count_discovery_pearson=compare(c[0],obs[0]),sttc_count_discovery_spearman=compare(c[0],obs[0],'spearman'),moving=mov)


def dist(vals):
    a=np.array([v for v in vals if v is not None]); return {k:float(f(a)) for k,f in [('min',np.min),('median',np.median),('max',np.max)]} if len(a) else None


def tally(R):
    same=lambda r,k:tuple(r['sttc_trio'][k]['best'])==tuple(r['count_selected'])
    return dict(n=len(R),sttc_exact_discovery=sum(same(r,0) for r in R),sttc_exact_held=sum(same(r,1) for r in R),
        sttc_exact_both=sum(same(r,0) and same(r,1) for r in R),sttc_held_positive=sum(r['sttc_trio'][1]['score']>0 for r in R),
        controlled=sum(r['sttc_controls'] is not None for r in R),sttc_pass=sum(r['sttc_controls_pass'] is True for r in R),
        held_sttc=dist([r['sttc_trio'][1]['score'] for r in R]),sttc_vs_count_held_pearson=dist([r['sttc_count_held_pearson'] for r in R]),
        sttc_vs_count_held_spearman=dist([r['sttc_count_held_spearman'] for r in R]),count_map_within=dist([r['count_map_agreement'] for r in R]),
        sttc_map_within=dist([r['sttc_map_agreement'] for r in R]), count_same_record_outranks_other_median=sum(r['count_map_agreement']>r['count_cross_held_median'] for r in R),
        sttc_same_record_outranks_other_median=sum(r['sttc_map_agreement']>r['sttc_cross_held_median'] for r in R),
        count_cross_held_median=dist([r['count_cross_held_median'] for r in R]),sttc_cross_held_median=dist([r['sttc_cross_held_median'] for r in R]),
        count_rolling_reserved_range=dist([max(u)-min(u) for r in R if len(u:=[q['count']['score'] for q in r['moving'][4:] if q['count']['score'] is not None])==3]),
        sttc_rolling_reserved_range=dist([max(u)-min(u) for r in R if len(u:=[q['sttc']['score'] for q in r['moving'][4:] if q['sttc']['score'] is not None])==3]),
        count_all_reserved_top=sum(all(w['count']['rank']==1 for w in r['moving'][4:]) for r in R),sttc_all_reserved_top=sum(all(w['sttc']['rank']==1 for w in r['moving'][4:]) for r in R))


def main():
    p=argparse.ArgumentParser();p.add_argument('archive',type=Path);p.add_argument('batch',type=Path);p.add_argument('out',type=Path);p.add_argument('--workers',type=int,default=2);a=p.parse_args()
    assert md5(a.archive.read_bytes()).hexdigest()==ARCHIVE and sha256(a.batch.read_bytes()).hexdigest()==BATCH_SHA
    batch=json.loads(a.batch.read_text())['rows']; task=[]
    with zipfile.ZipFile(a.archive) as z:
        for r in batch:
            blob=z.read(r['file']); assert sha256(blob).hexdigest()==r['sha256']; ids,_,t=extract(blob); assert list(ids)==r['absolute_ids'];task.append((r,t))
    with ProcessPoolExecutor(max_workers=a.workers) as p: R=list(p.map(process,task))
    M={r['file']:r for r in batch}
    for r in R:
        others=[s for s in R if s['file']!=r['file']]
        r['count_cross_held_median']=dist([compare(M[r['file']]['adjusted'][0],M[q['file']]['adjusted'][1]) for q in others])['median']
        r['sttc_cross_held_median']=dist([compare(r['sttc_maps'][0],q['sttc_maps'][1]) for q in others])['median']
    S=dict(all=tally(R),new=tally([r for r in R if not r['anchor']]),selected_14=tally([r for r in R if not r['anchor'] and r['adaptive']]),
           rolling_windows_evaluated=sum(len(r["moving"]) for r in R),windows_with_missing_edges=sum(w['missing_count']>0 or w['missing_sttc']>0 for r in R for w in r['moving']))
    assert len(R)==32 and len([r for r in R if r['sttc_controls']])==17
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'sttc-rolling-results.json').write_text(json.dumps(dict(relative_pairs=PAIRS,records=R,summary=S),ensure_ascii=False,allow_nan=False,separators=(',',':'))+'\n')
    with (a.out/'rolling-summary.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['file','start_s','end_s','part','count_mean_r','count_rank','count_vs_discovery','count_vs_previous','sttc_mean','sttc_rank','sttc_vs_discovery','sttc_vs_previous','missing_count','missing_sttc']);
        for r in R:
            for z in r['moving']:
                w.writerow([r['file'],z['start'],z['end'],z['part'],z['count']['score'],z['count']['rank'],z['count_vs_discovery'],z['count_vs_previous'],z['sttc']['score'],z['sttc']['rank'],z['sttc_vs_discovery'],z['sttc_vs_previous'],z['missing_count'],z['missing_sttc']])
    print(json.dumps(S,indent=2))

if __name__=='__main__':main()
