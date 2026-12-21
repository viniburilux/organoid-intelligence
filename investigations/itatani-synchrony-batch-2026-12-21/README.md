# The 32-record Itatani synchrony check

**The original trio did not generalize as the dominant pattern.** Only 1 of 30 new eligible recordings met the fixed recurrence rule, and its effect was small: held-out mean adjusted r=0.024, versus 0.761 and 0.799 in the two original recordings. The other 29 did not pass. Other triplets repeatedly led in 14 of the 30, so the result is a limit on this specific trio, not on synchronous activity in the dataset.

![Batch results: primary and secondary outcomes in each of four blocks, and the held-out values for the two original examples and the one new recurrence](itatani-batch.png)

## What passed and what did not

| Block | Fixed relative positions, original channel IDs | New recordings | Exact recurrence | Did not recur | Fixed trio above both nulls, any rank | Repeated best trio, chosen without fixing IDs |
|---|---|---:|---:|---:|---:|---:|
| org0 | 5, 6, 7 | 7 | 1 | 6 | 4 | 0 |
| org1 | 13, 14, 15 | 10 | 0 | 10 | 7 | 7 |
| org2 | 21, 22, 23 | 10 | 0 | 10 | 6 | 5 |
| org3 | 29, 30, 31 | 3 | 0 | 3 | 1 | 2 |
| **New cohort** | | **30** | **1** | **29** | **18** | **14** |

- **Primary:** the fixed relative trio 5/6/7 must rank first out of 56 in both halves and beat both temporal controls at Monte Carlo p≤0.01. `fs426-org0` alone passed among new files (discovery 0.0251, held-out 0.0245; circular p=0.008 and within-second p=0.009). Its rank and temporal-control outcome recurred; the large effect seen in the original examples did not. The two original files were excluded from the new denominator; counting those prior examples separately gives 2/2 anchors and 3/32 overall.
- **Across new acquisition groups:** among 25 files from the 13 fs IDs not previously analyzed, 1/25 passed and 24/25 did not. The one group with a new primary pass was fs426. Neither org1 nor org2 matched the fixed recurrence criterion inside fs426. Org1 nevertheless had a different dominant trio (relative 1/2/3; absolute 9/10/11), with adjusted held-out r=0.962; its own controls passed. Same fs does not imply simultaneous recording or proven use of the same physical chip.
- **Temporal coupling remains:** even when the original-position trio was not number one, it cleared both temporal controls in some files across all four blocks. In addition, the discovery-selected best trio reproduced its top rank and beat selection-aware controls in 14/30 (11 fs groups), all with different relative labels from 5/6/7. Neither of these secondary results meets the definition of recurrence of the specific dominant trio.

## Interpretation

The only new exact recurrence remained in org0, with the same absolute IDs as the two original examples, and was very small. No new recording in org1–org3 had equivalent positions as its dominant trio in both halves. This is inconsistent with a general dominant 5/6/7-relative pattern in these files. It is compatible with block-specific sampling or acquisition, but does not establish that the block, wiring or detector caused it. Different trios and weaker alignment at the equivalent positions recur elsewhere, consistent with heterogeneous coactivity. The block labels are not an electrode-coordinate map. Without per-record hardware mapping, raw voltage, or matched controls, this comparison does not identify biological versus technical causation. It does not measure PCIst or test any evoked response.

## Protocol and provenance

The [fixed plan](PROTOCOL.md) was written before reading any coactivity results in the 30 new files. This was not a public preregistration. Methods: first 400 seconds only; 50 ms bins; first 200 s fit the adjustment of each channel in a pair using the count summed across the other six; last 200 s apply the same coefficients without refitting. Both nulls use 999 draws with refitting on surrogate discovery: independent channel circular shifts and independently permuted counts within one-second blocks. The secondary free-selection statistic reselects the trio on surrogate discovery. Null comparisons are descriptive per recording; no pooled p-value or hardware-independence assumption.

Source: N. Itatani, *Human forebrain organoids spontaneous activities spike data*, [Zenodo v1, DOI 10.5281/zenodo.18298694](https://zenodo.org/records/18298694), CC BY 4.0. Archive `Indiv_organoids.zip` matched MD5 `0ca4215ca670bfcd7d66eb7da378fac9` and all member CRCs. [The article](https://www.nature.com/articles/s42003-026-11439-7) describes the 45 included organoids. Here the archive contains 45 files and 16 fs IDs; 32 recordings in 15 fs groups pass the deliberately different eligibility rule for this analysis. Files excluded by that rule are not classified as nonrecurrences. No archived signal or spike timestamps are redistributed in this folder.

- [Eligibility and exclusion ledger for all 45 files](archive-inventory.csv)
- [Per-record results for 32 files](per-record.csv) and [all raw/adjusted pairs, grouped summaries and control statistics](batch-results.json)
- [Batch runner](run_batch.py), [shared two-record analysis functions](itatani_followup.py) and [figure code](render_batch.py)
- [Earlier two-record result](../itatani-synchrony-2026-12-21/README.md)

Reproduce with Python, NumPy, h5py and Matplotlib:

```sh
OPENBLAS_NUM_THREADS=1 python run_batch.py /path/to/Indiv_organoids.zip results --workers 2
python render_batch.py results/batch-results.json results/itatani-batch.png
```
