# Spontaneous spike synchrony: a frozen second-record check

**Finding.** The same channel-label trio (5, 6, 7) ranks first in both halves of both recordings under the primary adjustment. The held-out mean correlation exceeds every draw in both temporal controls per recording. Within-second shuffling nevertheless retains appreciable structure. Reference choice changes the size of the effect, even where the ranking holds.

| Recording | Source length / analyzed | Raw map agreement | Adjusted map agreement | Discovery trio mean adjusted r, discovery → held-out | Held-out rank |
|---|---:|---:|---:|---:|---:|
| `fs363-org0.mat` | 400 s / 400 s | 0.972 | 0.967 | 0.719 → 0.761 | 1/56 |
| `fs367-org0.mat` | 600 s / first 400 s | 0.985 | 0.979 | 0.752 → 0.799 | 1/56 |

![Four adjusted heatmaps comparing 0–200 s and 200–400 s in each recording, plus a table of observed and temporal-control scores](itatani-followup.png)

## What survived

**A second archived recording.** `fs367-org0.mat` was the first eligible member in numerical order after excluding session 363, using only duration, channel IDs and nonzero per-half counts, before inspecting correlations. Metadata distinguish session/source IDs 363 and 367; `org_id=0` in each is a within-session label. We do not independently establish cell identity, recording-device independence or specimen identity from the archive. The same labels were not imposed on the second analysis. In each recording we ranked all 56 trios on the discovery half, then evaluated the selected trio on the held-out half; the best trio also happened to match there. The strongest discovery pair changed from 5–7 (held-out r=0.733) to 5–6 (held-out r=0.812).

**Actual timing contributes.** Independently circular-shifting each channel largely removes the signal by this measure. Permuting the 50 ms bins separately for each channel within one-second blocks leaves slower activity patterns and some of the score. For each surrogate, the adjustment was fit again and the trio reselected on surrogate discovery before held-out scoring.

| Recording | Held-out observed | Circular, median / 99th percentile | Within-second shuffle, median / 99th percentile |
|---|---:|---:|---:|
| `fs363-org0.mat` | 0.761 | -0.003 / 0.059 | 0.386 / 0.467 |
| `fs367-org0.mat` | 0.799 | -0.005 / 0.105 | 0.425 / 0.548 |

There were zero draws at or above the observed score out of 999 per condition and recording (Monte Carlo upper-tail calculation with the +1 correction: 0.001 each). These are surrogate comparisons, not evidence of a population effect. In particular, within-second shuffle still gave substantial median adjusted **map** agreement: 0.902 and 0.846. The observed trio strength, rather than only map similarity, is the important contrast.

**References and omissions.** For the complete channel set, the held-out trio mean ranges from 0.553 to 0.795 in the first file and 0.799 to 0.891 in the second, using the sum, count of active reference channels, and a standardized first principal component. Across 27 configurations per recording (three reference signals, each with all channels or one omitted), the retained trio or its two surviving members rank first on held-out. There was one training exception: with channel 5 removed and the count-sum reference in the second file, the surviving 6–7 pair ranks second in discovery, first on held-out. Dropping a member ranks the surviving pair against pairs; it does not test the missing member. See the full configurations in the results JSON.

## What this does not establish

These are archived spontaneous spike times, not raw voltages and not stimulus-evoked trials. A common recording or detection feature, shared source, or other shared activity could produce repeated channel-label coupling. The result does not establish direct connectivity, confirm separate generators or distinct biological specimens, measure PCIst, or test the Nadimi recordings. The two controls address the stated timing nulls only; the within-second shuffle destroys fine serial dependence as well as cross-channel alignment. Conclusions cannot be generalized from two files. A next step is a prospectively selected batch with acquisition metadata and the same rule, reporting failures as well as matches.

## Reproduction

- [Fixed protocol](PROTOCOL.md) was written before inspection of correlations in the second file; it was not publicly preregistered.
- [Analysis code](itatani_followup.py), [all pair and leave-one-out results](itatani-results.json), [all surrogate scores](itatani-temporal-nulls.csv), [figure script](render_itatani_followup.py).
- Input is Naoya Itatani, *Human forebrain organoids spontaneous activities spike data*, [Zenodo v1, DOI 10.5281/zenodo.18298694](https://zenodo.org/records/18298694), CC BY 4.0. No archived signal file is redistributed here. The source lists MD5 `0ca4215ca670bfcd7d66eb7da378fac9` for `Indiv_organoids.zip`. This run used the two member files, with independent CRC and exact SHA-256 checks; the archive-mode code also checks the full ZIP MD5 and deterministically reselects the second recording. The full archive digest was not recomputed in member mode.
- With Python, NumPy, h5py and Matplotlib:

```sh
python itatani_followup.py /path/to/Indiv_organoids.zip results
python render_itatani_followup.py results/itatani-results.json results/itatani-followup.png
```

Both halves use 50 ms nonoverlapping spike counts. For each pair, a linear adjustment on the summed counts of the other six channels is learned in the first 200 s and applied without refitting. "Map agreement" means Pearson correlation of the 28 off-diagonal pair coefficients between halves; it is not a significance test. The numbers above were cross-checked using separate direct regressions and SVD for the alternative reference.
