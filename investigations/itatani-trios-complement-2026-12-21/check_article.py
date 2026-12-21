"""Compare the paper's Fig. 2 source data against the same archive, numerically.
Usage: python check_article.py Indiv_organoids.zip all_fig_table_data_revision2.xlsx output_folder
Requires openpyxl, numpy, scipy and h5py. Source data: https://zenodo.org/records/22755004.
"""
import argparse,csv,io,json,zipfile
from pathlib import Path
from hashlib import md5

import h5py
import numpy as np
from openpyxl import load_workbook
from run_sttc_rolling import PAIRS,sttc
from itatani_followup import ARCHIVE

WORKBOOK='922729660e0f3f651da4e0e282f544bc'

def main():
    p=argparse.ArgumentParser(); p.add_argument('archive',type=Path); p.add_argument('workbook',type=Path); p.add_argument('out',type=Path); a=p.parse_args()
    assert md5(a.archive.read_bytes()).hexdigest()==ARCHIVE
    assert md5(a.workbook.read_bytes()).hexdigest()==WORKBOOK
    w=load_workbook(a.workbook,read_only=True,data_only=True)
    ref=list(w['Fig2_a'].values); A=np.array([r[1:9] for r in ref[1:9]],dtype=float); V=np.array([A[i,j] for i,j in PAIRS]);
    table={r[0]:tuple(r[1:5]) for r in list(w['Fig2_cdef'].values)[1:] if r[0]}
    a.out.mkdir(parents=True,exist_ok=True); rows=[]
    with zipfile.ZipFile(a.archive) as z:
        assert {n.removesuffix('.mat') for n in z.namelist()}==set(table)
        for n in z.namelist():
            with h5py.File(io.BytesIO(z.read(n))) as f:
                d=float(f['metadata/recording_duration'][0,0]); T=[f[r][()].ravel() for r in f['spike_times'][()].ravel()]
            u=sttc(T,.020,d); stats=table[n.removesuffix('.mat')]; full=bool(np.isfinite(u).all())
            rows.append(dict(file=n,seconds=d,n_pairs=int(np.isfinite(u).sum()),paper_mean_sttc=stats[0],paper_observed_pairs=stats[2],paper_significant_pairs=stats[3],
                recomputed_mean_sttc_finite_pairs=float(np.nanmean(u)),recomputed_pairs_above_035=int((u>.35).sum()),
                fig2a_max_abs_difference=float(np.max(np.abs(V-u))) if full else None,
                fig2a_pearson=float(np.corrcoef(V,u)[0,1]) if full else None))
    a.out.mkdir(parents=True,exist_ok=True)
    with (a.out/'paper-fig2-crosswalk.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    ordered=sorted((r for r in rows if r['fig2a_max_abs_difference'] is not None),key=lambda r:r['fig2a_max_abs_difference'])
    s={'rows':len(rows),'full_pairs':len(ordered),'published_above_035':sum(r['paper_observed_pairs'] for r in rows),
       'published_significant_pairs':sum(r['paper_significant_pairs'] for r in rows),'closest_fig2a':ordered[:2]}
    print(json.dumps(s,indent=2))

if __name__=='__main__':main()
