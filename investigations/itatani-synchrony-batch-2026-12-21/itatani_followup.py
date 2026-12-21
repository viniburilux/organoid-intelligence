"""Two-record spontaneous spike comparison. Requires numpy and h5py.
Usage: python itatani_followup.py Indiv_organoids.zip output_folder
Or verify against extracted source: python itatani_followup.py --members folder output_folder
Data: N. Itatani, https://zenodo.org/records/18298694, CC BY 4.0.
"""
import argparse
import csv
from hashlib import md5, sha256
from itertools import combinations
import io
import json
from pathlib import Path
import re
import zipfile
from functools import lru_cache

import h5py
import numpy as np

PINS = {
    'fs363-org0.mat': '5b1462de9c7cbcf3803cf460cf00c0c5ea4ef56c32a84e67a121a9daaefa943c',
    'fs367-org0.mat': '3a27d621ee860e72e7ae87b3e01a8700533e8608bfb70672aff2ee4c49eb46b7',
}
ARCHIVE = '0ca4215ca670bfcd7d66eb7da378fac9'
SOURCE = 'https://zenodo.org/records/18298694'
N = 999
SEED = 20261221
IDS = tuple(range(8))


def extract(blob):
    with h5py.File(io.BytesIO(blob),'r') as f:
        ids=tuple(f['metadata/channel_ids'][()].ravel().astype(int))
        dura=float(f['metadata/recording_duration'][0,0])
        ts=[f[r][()].astype(float).ravel() for r in f['spike_times'][()].ravel()]
        assert [len(t) for t in ts]==[f[r].size for r in f['amplitudes'][()].ravel()]
    assert all(np.isfinite(t).all() and (np.diff(t)>=0).all() and ((t>=0)&(t<dura)).all() for t in ts)
    return ids,dura,ts


def bins(ts):
    edges = np.arange(8001)/20
    y=np.array([np.diff(np.searchsorted(ch,edges,'left')) for ch in ts]).T.astype(np.float64)
    assert (y.sum(axis=0)==[np.sum(ch<400) for ch in ts]).all()
    return y[:4000],y[4000:]


@lru_cache(None)
def index(ids):
    pairs=list(combinations(ids,2)); trios=list(combinations(ids,3))
    ix=np.array([[pairs.index(p) for p in combinations(t,2)] for t in trios])
    ii,jj=np.array(pairs).T
    others=np.array([[k for k in ids if k not in p] for p in pairs])
    mask=np.zeros((8,len(pairs)))
    mask[others,np.arange(len(pairs))[:,None]]=1
    return pairs,trios,ix,ii,jj,others,mask


def moments(y):
    z=y-y.mean(axis=0)
    return z,z.T@z


def matrices(x,y,ids=IDS,mode='sum'):
    pairs,trios,ix,i,j,others,mask=index(ids)
    A,C=moments(x); B,D=moments(y)
    if mode=='sum':
        stats=[(V,V@mask,np.sum(mask*(V@mask),axis=0)) for V in (C,D)]
    else:
        if mode=='active':
            P,Q=[(z>0).astype(float)@mask for z in (x,y)]
        elif mode=='pc1':
            p,q=[],[]
            for keep in others:
                s=x[:,keep].std(axis=0); s[s==0]=1
                ref=A[:,keep]/s
                _,vecs=np.linalg.eigh(ref.T@ref)
                w=vecs[:,-1] / s
                p.append(A[:,keep]@w); q.append(B[:,keep]@w)
            P,Q=np.array(p).T,np.array(q).T
        else: raise ValueError(mode)
        P-=P.mean(axis=0); Q-=Q.mean(axis=0)
        stats=[(V,Z.T@R,(R**2).sum(axis=0)) for V,Z,R in ((C,A,P),(D,B,Q))]
    rr=np.arange(len(pairs)); _,c,v=stats[0]
    # Centering each half for covariance is algebraically equivalent to using the
    # training intercept and then computing Pearson r, which removes constants.
    bi=np.divide(c[i,rr],v,out=np.zeros_like(v),where=v>0)
    bj=np.divide(c[j,rr],v,out=np.zeros_like(v),where=v>0)
    raw,res=[],[]
    for M,k,w in stats:
        u= k[i,rr]; z=k[j,rr]
        raw.append(M[i,j]/np.sqrt(M[i,i]*M[j,j]))
        v1=M[i,i]-2*bi*u+bi*bi*w; v2=M[j,j]-2*bj*z+bj*bj*w
        res.append((M[i,j]-bi*z-bj*u+bi*bj*w)/np.sqrt(v1*v2))
    ans=np.array(raw),np.array(res)
    assert np.isfinite(ans).all()
    return ans


def rank(v,k):
    return int(np.flatnonzero(np.argsort(-v,kind='stable')==k)[0])+1


def select(res,ids=IDS):
    _,trios,ix,*_=index(ids)
    values=res[:,ix].mean(axis=2)
    k=int(values[0].argmax()); h=int(values[1].argmax())
    return trios[k],trios[h],values[:,k],rank(values[1],k)


def robust(x,y,trio):
    rows=[]
    for mode in ('sum','active','pc1'):
        for drop in (None,*IDS):
            ids=tuple(i for i in IDS if i!=drop)
            focus=tuple(i for i in trio if i!=drop)
            _,e=matrices(x,y,ids,mode)
            pairs,trios,ix,*_=index(ids)
            labels,values=(pairs,e) if len(focus)==2 else (trios,e[:,ix].mean(axis=2))
            k=labels.index(focus)
            rows.append(dict(reference=mode,dropped=drop,focus=focus,train_r=float(values[0,k]),held_r=float(values[1,k]),
                             train_rank=rank(values[0],k),held_rank=rank(values[1],k),candidates=len(labels)))
    return rows


def circular(z,rng):
    offsets=rng.integers(20,3981,8)
    return z[(np.arange(len(z))[:,None]-offsets)%len(z),np.arange(8)]


def shuffle_seconds(z,rng):
    cube=z.reshape(-1,20,8)
    order=rng.permuted(np.broadcast_to(np.arange(20)[None,:,None],cube.shape),axis=1)
    return np.take_along_axis(cube,order,axis=1).reshape(z.shape)


def corr(d):
    return float(np.corrcoef(d)[0,1])


def controls(x,y,rng,observed):
    summaries={}; output=[]
    for name,transform in (('circular',circular),('within_second',shuffle_seconds)):
        scores=[]; agreement=[]
        for k in range(N):
            a,b=transform(x,rng),transform(y,rng)
            _,e=matrices(a,b)
            q=float(select(e)[2][1]); c=corr(e)
            scores.append(q); agreement.append(c)
            output.append((name,k+1,q,c))
        q=np.asarray(scores)
        summaries[name]=dict(n=N,median=float(np.median(q)),p95=float(np.quantile(q,.95)),p99=float(np.quantile(q,.99)),
                             at_or_above=int(np.count_nonzero(q>=observed)),monte_carlo_p=float((1+(q>=observed).sum())/(1+N)),
                             median_map_agreement=float(np.median(agreement)))
    return summaries,output


def analyze(name,b,rng):
    assert sha256(b).hexdigest()==PINS[name]
    ids,dura,ts=extract(b); assert ids==IDS and dura>=400
    x,y=bins(ts); assert (x.sum(axis=0)>0).all() and (y.sum(axis=0)>0).all()
    a,e=matrices(x,y)
    trio,held,scores,held_rank=select(e)
    k=int(e[0].argmax()); pairs=index(IDS)[0]
    ns,nd=controls(x,y,rng,scores[1]); rr=robust(x,y,trio)
    within=[not set(p)<=set(trio)|{4} for p in pairs] if name=='fs363-org0.mat' else None
    return dict(member=name,sha256=PINS[name],source_duration=dura,full_counts=[len(t) for t in ts],
                used_counts=[z.sum(axis=0).astype(int).tolist() for z in (x,y)],raw=a.tolist(),adjusted=e.tolist(),
                map_raw=corr(a),map_adjusted=corr(e),raw_mean=a.mean(axis=1).tolist(),adjusted_mean=e.mean(axis=1).tolist(),
                map_adjusted_excluding_internal_4_to_7=corr(e[:,within]) if within is not None else None,
                discovery_trio=trio,held_out_best_trio=held,discovery_trio_r=scores.tolist(),held_out_rank_of_discovery_trio=held_rank,
                discovery_top_pair=pairs[k],discovery_top_pair_r=e[:,k].tolist(),controls=ns,robustness=rr),nd


def candidates(zipf):
    pat=re.compile(r'^fs(\d+)-org(\d+)\.mat$')
    names=sorted((n for n in zipf.namelist() if (m:=pat.fullmatch(n)) and int(m[1])!=363),
                 key=lambda n:tuple(map(int,pat.fullmatch(n).groups())))
    log=[]
    for n in names:
        b=zipf.read(n)
        ids,d,ts=extract(b)
        z=bins(ts) if ids==IDS and d>=400 else ()
        ok=bool(z and all((s.sum(axis=0)>0).all() for s in z))
        log.append(dict(member=n,source_duration=d,eligible=ok))
        if ok: return n,b,log
    raise RuntimeError('No eligible recording')


def main():
    p=argparse.ArgumentParser(); p.add_argument('input',type=Path); p.add_argument('out',type=Path); p.add_argument('--members',action='store_true'); a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    i,n=list(PINS)
    if a.members:
        blobs={p:(a.input/p).read_bytes() for p in PINS}; log=[dict(member=n,source_duration=600,eligible=True)]; archive_verified=False
    else:
        data=a.input.read_bytes(); assert md5(data).hexdigest()==ARCHIVE
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            assert len(z.namelist())==45
            chosen,b,log=candidates(z); assert chosen==n
            blobs={i:z.read(i),n:b}; archive_verified=True
    rng=np.random.Generator(np.random.PCG64(SEED))
    records=[]; null=[]
    for name,blob in blobs.items():
        r,d=analyze(name,blob,rng); records.append(r); null.extend((name,*row) for row in d)
    (a.out/'itatani-results.json').write_text(json.dumps(dict(source=SOURCE,license='CC BY 4.0',expected_archive_md5=ARCHIVE,
         archive_md5_verified_in_this_run=archive_verified,selection_log=log,seed=SEED,n_per_control=N,pairs=index(IDS)[0],records=records),indent=2)+'\n')
    with (a.out/'itatani-temporal-nulls.csv').open('w',newline='') as f:
        w=csv.writer(f); w.writerow(['record','control','draw','held_out_mean_r','map_agreement']); w.writerows(null)
    for r in records:
        print(json.dumps({k:v for k,v in r.items() if k not in ('robustness','raw','adjusted')},indent=2))

if __name__=='__main__': main()
