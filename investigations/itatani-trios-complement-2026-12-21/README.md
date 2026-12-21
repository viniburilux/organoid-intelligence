# Recurrent coactivity trios: catalogue, article comparison and temporal exploration

## 1. Start with the paper

[Article comparison](ARTICLE-COMPARISON.md) comes first. Itatani and Zavaglia already published 20 ms STTC maps and heterogeneous functional connectivity on these same archived recordings. Their Fig. 2a source matrix is a nearly exact numerical match to `fs363-org0` (r=0.9999996; max pair error 0.001083), and the strongest raw channels in that example are the positions we called 5/6/7. STTC and the raw example are comparisons, not new findings here. The paper also explicitly says channel indices do not map to consistent biological identities across organoids.

## 2. Follow-up on the 14 previously selected cases

The [prior batch](../itatani-synchrony-batch-2026-12-21/README.md) froze a test of the original 5/6/7 pattern across 30 new records. It passed in 1/30 (29 did not pass), and the one match was weak (held-out mean adjusted r=0.024 versus the two prior examples at 0.761 and 0.799). We also found a stable highest-ranked trio under the sum reference in 14/30, each passing both selection-aware temporal controls. Those 14 form this follow-up subset, so the catalogue and associations are conditional on prior selection, not a fresh population validation.

![Catalogue of recurrent trios and how many retain the same highest trio under alternate measures](trios-comparison.png)

| Relative trio | Number of recordings | Recording IDs |
|---|---:|---|
| 0/1/2 | 5 | fs363-org3, fs373-org1, fs373-org3, fs375-org2, fs419-org1 |
| 1/2/3 | 3 | fs363-org2, fs371-org1, fs426-org1 |
| 0/5/7 | 2 | fs417-org1, fs535-org2 |
| 4/5/6 | 2 | fs379-org1, fs406-org2 |
| 2/3/4 | 1 | fs379-org2 |
| 2/5/7 | 1 | fs367-org1 |

**Positions and fs groups.** Inclusion counts for relative positions 0–7 were 7, 8, 10, 4, 3, 5, 2 and 3. Pair 1/2 was in 8/14. This is a concentration at some lower labels, not a pattern occupying only low positions or a calibrated test of physical location. Three of 11 fs groups had two selected files: exact labels recur in fs373 (0/1/2); fs363 shares 1/2 and fs379 shares 4 only. The same fs can span dates. An exploratory comparison to other eligible but nonselected files in those groups gives 1/16 exact discovery-label matches, not confirmed recurrence.

**Spike counts and strength.** The original held-out trio mean ranges from 0.132 to 0.962 (median 0.728). Total spike count bears little monotonic relation to this score (Spearman rho −0.152 in 14, +0.049 in all 30). Concentration of spike counts across eight channels has an inverse association (rho −0.477 in 14 and −0.252 in all 30); for the trio's share of spikes, −0.516 and −0.203. The relationship is smaller on the full eligible new group. Median trio share is 45.9%, ranging 5.1%–84.5%. See [results](complement-results.json) for all metrics, the discovery-count sensitivity and leave-one-fs-out range. No population p-value or causal inference; channel selection, count distributions and correlation estimates are linked.

**Reference robustness is partial.** With the number of active channels as reference, the original trio remains first in both halves and clears both controls in 13/14; with standardized PC1 it does so in 10/14. Ignoring rank, the original trio clears both alternative-reference controls in 14/14 and 12/14. Under PC1 a different trio can pass (11/14 when allowed to reselect). Reference choice can change strength sharply: `fs379-org1` drops from 0.954 with sum to 0.025 with PC1. In each alternate analysis, the reference model is trained on discovery only and the selection is repeated on surrogate discovery for control comparisons.

**Representation comparison, not a new STTC method.** On the same held-out 200 s segments, median Pearson agreement between the 28 signed pair values from residual count and raw STTC maps is 0.861 in the 14 (Spearman 0.692). The count-selected trio clears both raw STTC temporal controls in 13/14, but is the highest STTC trio in both halves only in 9/14. At 10 and 50 ms it is first in the held-out STTC map in 7/14 each (9/14 at 20 ms). Both original anchors are first in both halves and clear both STTC controls. The weak single exact batch recurrence `fs426-org0` does not pass the STTC controls. A useful negative case is `fs363-org2`: held-out adjusted count r=0.776 for its trio, but STTC≈−0.003 and neither control passes. Raw STTC does not remove the shared population reference; it is less tied to a count bin definition, not proof against common sources or detection artifacts.

## 3. Exploratory only: whole maps and moving windows

![Three fixed recording examples of how the same selected trios score over overlapping 100 s windows](rolling-examples.png)

Across the 30 new eligible recordings, the discovery map is closer to its *own* held-out map than to the median of other files' held-out maps in 29/30 using residual counts and 27/30 using raw STTC. Across files, the median same-record agreement is 0.766 and 0.602, respectively; the median of each record's cross-file medians is 0.062 and 0.078. This is a descriptive relative-ID comparison, not a test of individually identifiable biology or evidence separate from the cohort.

We evaluated seven 100 s windows per record, with 50 s overlap and with the sum-model coefficients fixed from 0–200 s. 30 of 224 windows have one or more unavailable pairs, which are recorded as missing. In the 14 selected files, the original trio is top in all three wholly reserved moving windows for 8/14 with residual counts and 1/14 with STTC. The median range in reserved-window scores is 0.089 in counts and 0.057 in STTC among files with all three scores; maximum ranges reach 0.725 and 0.785. One fixed contrast, `fs426-org1`, is top in every window under both representations. The original `fs367-org0` retains a high count score in some windows where the raw STTC score drops, and its boundary-crossing window is missing the original trio's score because positions 5 and 7 are silent there. A moving-window change is a clue, not a classified state, change-point test, or independent replicate.

**Conclusion.** There are measurable temporal patterns worth investigating, but neither the original 5/6/7 label nor other top identities are universally invariant. Some map structure remains within recordings and across representations; the top trio and magnitude can change with reference, metric and time. This neither establishes direct connectivity nor separates recording effects from biological sources.

## Reproduction and public provenance

- [Catalogue protocol](PROTOCOL.md) and [STTC/rolling protocol](PROTOCOL-STTC-ROLLING.md); locked before the respective computations. The rolling results are exploratory even though their analysis settings were fixed.
- [Catalogue CSV](trio-catalogue.csv), [catalogue and reference results](complement-results.json), [moving-window summaries](rolling-summary.csv), and [all rolling maps, STTC and controls](sttc-rolling-results.json).
- [Article source-data crosswalk](paper-fig2-crosswalk.csv), [source archive v1](https://zenodo.org/records/18298694), and [figure workbook v3](https://zenodo.org/records/22755004). Attributed to Naoya Itatani and Melissa Zavaglia as appropriate, CC BY 4.0. No archived timestamps or voltage recordings are redistributed.
- Use Python with NumPy, SciPy, h5py, openpyxl, and Matplotlib. Start from the [pinned batch results](../itatani-synchrony-batch-2026-12-21/batch-results.json).

```sh
OPENBLAS_NUM_THREADS=1 python run_complement.py /path/to/Indiv_organoids.zip ../itatani-synchrony-batch-2026-12-21/batch-results.json results --workers 2
OPENBLAS_NUM_THREADS=1 python run_sttc_rolling.py /path/to/Indiv_organoids.zip ../itatani-synchrony-batch-2026-12-21/batch-results.json results --workers 2
python check_article.py /path/to/Indiv_organoids.zip /path/to/all_fig_table_data_revision2.xlsx results
python render_figures.py results
```
