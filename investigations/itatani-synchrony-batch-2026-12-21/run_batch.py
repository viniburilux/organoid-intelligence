"""Run the fixed Itatani batch protocol. Requires numpy and h5py.
Example: OPENBLAS_NUM_THREADS=1 python run_batch.py Indiv_organoids.zip results --workers 2
The input is CC BY 4.0, N. Itatani, https://zenodo.org/records/18298694.
"""
import argparse
import collections
import concurrent.futures
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

import h5py
import numpy as np
from itatani_followup import ARCHIVE, N, SEED, bins, circular, corr, index, matrices, rank, shuffle_seconds

ANCHORS = {'fs363-org0.mat','fs367-org0.mat'}
FIXED = (5,6,7)
RULES = ('primary','fixed_timing','adaptive')


def decode(x):
    return ''.join(chr(int(y)) for y in x[()].ravel())


def extract(file, blob):
    with h5py.File(io.BytesIO(blob)) as h:
        m=h['metadata']
        fs,org=[int(m[k][0,0]) for k in ('fs_id','org_id')]
        d=float(m['recording_duration'][0,0]); source=decode(m['source_file'])
        ids=m['channel_ids'][()].ravel().astype(int).tolist()
        t=[h[r][()].astype(float).ravel() for r in h['spike_times'][()].ravel()]
        amps=[0 if h[r].attrs.get('MATLAB_empty',0) else h[r].size for r in h['amplitudes'][()].ravel()]
        assert file==(decode(h['organoid_id'])+'.mat')==f'fs{fs}-org{org}.mat'
    why=[]
    if d<400: why+=['duration_below_400']
    if not (0<=org<=3 and ids==list(range(8*org,8*(org+1))) and len(t)==8): why+=['channel_ids_or_shape']
    if [len(x) for x in t]!=amps: why+=['amplitude_length_mismatch']
    if not all(np.isfinite(q).all() and (np.diff(q)>=0).all() and ((q>=0)&(q<d)).all() for q in t): why+=['invalid_timebase']
    counts=[[int(np.sum((q>=s)&(q<s+200))) for q in t] for s in (0,200)]
    if not all(all(c for c in q) for q in counts): why+=['empty_channel_in_a_half']
    date=re.search(r'spont(\d{6})',source)
    row=dict(file=file,sha256=hashlib.sha256(blob).hexdigest(),fs=fs,org=org,source_duration_s=d,
             source_date_token=date[1] if date else None,absolute_ids=ids,counts_0_200=counts[0],counts_200_400=counts[1],
             eligible=not why,exclusions=why,anchor=file in ANCHORS)
    return row,t


def dist(scores, observed):
    n=int(np.sum(scores>=observed))
    return dict(median=float(np.median(scores)),p95=float(np.quantile(scores,.95)),p99=float(np.quantile(scores,.99)),
                at_or_above=n,p=(1+n)/(N+1))


def run(task):
    row,x,y=task
    pairs,trios,ix,*_=index(tuple(range(8))); f=trios.index(FIXED)
    a,e=matrices(x,y)
    tv=e[:,ix].mean(axis=2)
    k=int(np.argmax(tv[0])); h=int(np.argmax(tv[1]));
    fixed=tv[:,f].tolist(); adaptive=tv[:,k].tolist()
    rng=np.random.Generator(np.random.PCG64([SEED,row['fs'],row['org']]))
    null={}
    for name,transform in [('circular',circular),('within_second',shuffle_seconds)]:
        scores=np.empty((N,2))
        for i in range(N):
            _,r=matrices(transform(x,rng),transform(y,rng))
            values=r[:,ix].mean(axis=2)
            scores[i]=values[1,f],values[1,int(np.argmax(values[0]))]
        null[name]=dict(fixed=dist(scores[:,0],fixed[1]),adaptive=dist(scores[:,1],adaptive[1]))
    fixed_ok=all(x['fixed']['p']<=.01 for x in null.values())
    adaptive_ok=all(x['adaptive']['p']<=.01 for x in null.values())
    return row|dict(fixed_absolute=[row['absolute_ids'][k] for k in FIXED],fixed_r=fixed,
        fixed_rank=[rank(tv[i],f) for i in (0,1)],best_discovery=trios[k],best_held=trios[h],
        adaptive_r=adaptive,adaptive_held_rank=rank(tv[1],k),nulls=null,
        primary=bool(k==h==f and fixed_ok),fixed_timing=bool(fixed_ok),adaptive=bool(k==h and adaptive_ok),
        map_raw=corr(a),map_adjusted=corr(e),raw=a.tolist(),adjusted=e.tolist())


def agg(rows):
    return {'n':len(rows),**{rule:sum(r[rule] for r in rows) for rule in RULES}}


def groups(rows,key):
    return {n:agg([x for x in rows if x[key]==n]) for n in sorted(set(r[key] for r in rows))}


def write_csv(path,rows):
    fieldnames=list(rows[0]);
    with path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames); w.writeheader()
        for x in rows:
            w.writerow({k:json.dumps(v,separators=(',',':')) if isinstance(v,(list,tuple,dict)) else v for k,v in x.items()})


def main():
    arg=argparse.ArgumentParser(); arg.add_argument('archive',type=Path); arg.add_argument('out',type=Path); arg.add_argument('--workers',type=int,default=1); a=arg.parse_args()
    blob=a.archive.read_bytes(); assert hashlib.md5(blob).hexdigest()==ARCHIVE
    a.out.mkdir(parents=True,exist_ok=True); inventory=[]; tasks=[]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        assert len(z.namelist())==45 and z.testzip() is None
        for file in z.namelist():
            row,t=extract(file,z.read(file)); inventory.append(row)
            if row['eligible']:
                x,y=bins(t)
                assert x.sum(axis=0).tolist()==row['counts_0_200'] and y.sum(axis=0).tolist()==row['counts_200_400']
                tasks.append((row,x,y))
    assert len(tasks)==32 and len({r['fs'] for r,x,y in tasks})==15
    write_csv(a.out/'archive-inventory.csv',inventory)
    with concurrent.futures.ProcessPoolExecutor(max_workers=a.workers) as pool:
        rows=list(pool.map(run,tasks))
    new=[r for r in rows if not r['anchor']]; external=[r for r in new if r['fs'] not in (363,367)]
    assert len(new)==30 and len(external)==25 and len({r['fs'] for r in external})==13
    paired_fs=[fs for fs in sorted({r['fs'] for r in rows}) if {r['org'] for r in rows if r['fs']==fs}&{0} and any(r['org']>0 for r in rows if r['fs']==fs)]
    def paired(fs):
        here=[r for r in rows if r['fs']==fs]; return {str(r['org']):{'primary':r['primary'],'anchor':r['anchor']} for r in here}
    summary={'all':agg(rows),'anchors':agg([r for r in rows if r['anchor']]),'new':agg(new),'new_fs_only':agg(external),
             'new_by_org':groups(new,'org'),'new_fs_only_by_org':groups(external,'org'),'new_by_fs':groups(new,'fs'),
             'new_primary_fs':sorted({r['fs'] for r in new if r['primary']}),'matched_fs_patterns':{fs:paired(fs) for fs in paired_fs}}
    (a.out/'batch-results.json').write_text(json.dumps({'source_md5':ARCHIVE,'draws':N,'fixed_local':FIXED,'summary':summary,
         'relative_pairs':index(tuple(range(8)))[0],'rows':rows},indent=2)+'\n',encoding='utf-8')
    flat=[]
    for q in rows:
        v={k:q[k] for k in ('file','fs','org','anchor','fixed_absolute','fixed_r','fixed_rank','best_discovery','best_held','adaptive_r','adaptive_held_rank','primary','fixed_timing','adaptive','map_raw','map_adjusted')}
        for c,s in q['nulls'].items():
            for fixed,stats in s.items():
                for k,t in stats.items(): v[f'{c}_{fixed}_{k}']=t
        flat.append(v)
    write_csv(a.out/'per-record.csv',flat)
    print(json.dumps(summary,indent=2),flush=True)

if __name__=='__main__': main()
