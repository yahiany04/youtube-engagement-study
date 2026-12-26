# YouTube video length, posting frequency and engagement

CSCI322 • Fall 2026 • Team 28 • Project 9 • Questions 1 and 2

Read the [report](../publications/Playback-report.pdf) or [download the presentation](../publications/Playback-presentation.pptx). The public copy replaces the student roster with study totals. The original course archive stays with the team.

[Live dashboard](https://yahiany04.github.io/youtube-engagement-study/) · [GitHub repository](https://github.com/yahiany04/youtube-engagement-study)

## Public files and reproducibility

Open [the dashboard](https://yahiany04.github.io/youtube-engagement-study/) or open index.html at the repository root. To rebuild the dashboard data from the published tables, run `python tools/build.py analysis/results` at the repository root. Only Python's standard library is required.

The public results folder contains aggregate tables and selected numerical columns without identifiers. It omits the candidate directory, original API responses, individual video records and review logs. The file descriptions below document the full study, including private inputs and outputs. Figures and the public report discuss two public YouTube channels by name.

## Reproduce the full study with the course inputs

To run the full pipeline, use a separate working copy of this folder. Copy the course files data/snapshot.zip and data/replication.zip into its data folder before running the commands below. The runner writes full tables locally. Keep the outputs in that separate copy to avoid publishing private inputs or identifiers.

Use Python 3.12.10 in a clean environment. The following Windows commands assume the current folder contains run.py. Installation needs access to packages or a local wheel directory. Once installed, the analysis uses only the included files. No credentials are required.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe run.py
~~~

In an activated environment the single analysis command is **python run.py**. The exact versions used on Windows are in requirements-lock.txt. Direct dependencies appear in requirements.txt.

1. src/prepare.py reads the saved decisions and 206 channel files in data/snapshot.zip. It checks metadata, identifier syntax, uniqueness, timestamps and counts, then rebuilds the analysis data.
2. src/analysis.py computes channel comparisons, diagnostics and confidence intervals with reproducible random seeds. The main sample includes 24,388 uploads. There are 23,491 complete engagement rates.
3. src/additional.py reproduces the additional checks from the team's extra_checks.py, including rank correlations and group comparisons. It analyzes 50 more uploads from the same collection day only in the lower-threshold analysis.
4. src/figures.py, src/sensitivity.py, src/periods.py and src/profiles.py draw all 16 figures. src/validate.py recalculates medians, ranks, extended samples and group tests independently. Expect a PASS line and a completion message. Recheck the generated files with **python -m src.validate**.
5. Report and slides are edited interpretations of this fixed snapshot. The analysis rebuilds their evidence tables and charts. It leaves the Office files unchanged.

## Protect the inputs

Keep the ZIP intact. CSVs use UTF-8. Import IDs and titles as text, with spreadsheet formula conversion disabled. Avoid opening and resaving through automatic spreadsheet type inference. Each of 299 IDs beginning with a hyphen was lost in a prior export. The reconstructed CSV matches the original clean table by ID across 18 fields. The runner refuses invalid or changed data/videos.csv before any duplicate filtering. If it was edited, move that file aside and rerun to reconstruct it from the snapshot. Keep the old copy for diagnosis.

## Find each result

| Question | Evidence in results |
|---|---|
| Who was sampled? | channel_decisions.csv, sampling_strata.csv, coverage.csv |
| Which values are missing or unusual? | missingness.csv, distributions.csv, outlier_flags.csv, summary.json |
| Q1 within creators | paired_channels.csv, cutoffs.csv, duration_bins.csv, duration_correlations.csv |
| Q1 other checks | q1_checks.csv, q1_models.csv |
| Q2 across creators | channels.csv, frequency_checks.csv, q2_models.csv, influence.csv |
| How much does the ten-upload rule matter? | expanded_channels.csv, expanded_frequency.csv |
| Do upload gaps matter? | spacing_channels.csv, spacing_tests.csv, spacing_contrasts.csv, spacing_models.csv |

## Collection method

The data come from a single source, the YouTube Data API v3. The 60 exact queries and subscriber boundaries are in src/collector.py. The study uses public uploads from 1 June to 23 November 2026 UTC and statistics observed on 24 December. The sample covers Arabic and English search terms in Education, Entertainment, Food, Gaming and Tech. Search ranking, the first matching query group, a seeded draw and manual review limit representativeness. The 300 stored candidates and their review flags define the reproducible starting point. Search results and channels can change. The original per-channel review reasons and relabeling history are unavailable.

The optional live collector is separate from run.py. With an authorized YT_API_KEY set locally and available quota, run **python src/collector.py channels label**, review keep flags in the dated followup directory, then run **python src/collector.py videos label** on the same UTC date. Replace label with a new simple identifier for each draw. Never put a key in a script or submission. A new draw will differ from this snapshot. Keep its results separate.

[YouTube Data API overview](https://developers.google.com/youtube/v3/getting-started) · [Public API credentials](https://developers.google.com/youtube/registering_an_application) · [Quota guide](https://developers.google.com/youtube/v3/determine_quota_cost)

## Independent collection on 26 December 2026

The separate follow-up used the same public API, search terms and original publication window. The draw deliberately gives more places to underrepresented cells. See **Follow-up design.md**. Results are kept separate because counts accumulated for two more days. Language and topic describe search groups and may differ from a creator’s actual content.

The follow-up excluded all 300 original candidates. Of 1,287 eligible candidates, 108 were drawn. 106 channels supplied at least ten uploads each. The eligible rows include 25,480 complete rates among 25,988 videos. The offline runner reads data/replication.zip, reproduces the seed-322 draw, checks that IDs do not overlap and regenerates data/replication_videos.csv and the results/replication_ tables.

For a separate future collection, first reproduce the baseline. Then optionally run **python followup.py** with the YouTube-only key in YT_API_KEY to draw candidates, followed by **python followup.py collect** on the same UTC date to fetch public observations. It uses the channel_decisions and sampling_strata outputs, stores dated responses locally, and leaves both packaged snapshots unchanged. Search ranking and counts change over time. Never combine later observations with the fixed snapshot. API requests consume quota. The dated followup working directory is excluded from the package.


## Channels and repeated periods

Open **Channel directory.html** for 314 collected channels. Its filter distinguishes the 300 channels with at least ten eligible uploads from the 14 below that threshold. The 50,439 collected records include 63 uploads below the main threshold. The main samples contain 50,376 eligible videos, of which 48,971 had both counts. In candidate_audit.csv a blank upload count indicates no collection attempt. The 94 original exclusions and 1,179 follow-up channels outside the draw have no observed upload count.

For Q1 the primary statistic is the median across creators of the difference between their shorter and longer video medians. For Q2 the exposure is uploads per week. The outcome is the arithmetic mean of each channel’s complete per-video rates. We report the median as a sensitivity check. The optional two-point comment score is exploratory.

The six 28-day periods begin on 1 June and end on 15 November 2026. The primary within-creator check uses adjacent non-overlapping pairs with different upload counts and at least three complete rates in both periods. The second rule requires five. The third rule shifts the start eight days to cover 9 June through 23 November and uses three. Dates use UTC. Publishing time defines the groups. The engagement values are cumulative as of each snapshot. They do not measure activity during the blocks.

| File in results/ | Interpretation |
|---|---|
| adjusted_frequency.csv | Separate regressions of channel means on log2 weekly frequency, posting-gap variability, log subscribers, fraction up to five minutes, topic and language. HC3 standard errors, confidence intervals, variance inflation and influence checks. |
| frequency_bands.csv | Median channel means in four descriptive frequency groups with lower endpoints included. |
| period_pairs.csv | Earlier and later blocks, upload counts, counts with complete engagement and period means. The busier period minus the quieter one gives gap in percentage points. |
| period_channels.csv | Average of qualifying pair gaps within each creator. Each creator counts once within a rule. |
| period_checks.csv | Across-creator average gap, pointwise 95% percentile interval from 10,000 channel draws, sign test and Holm adjustment across six sign tests. earlier_gap and later_gap summarize pairs by order. |
| period_sensitivity.csv | medians throughout or withholding rates with likes greater than views. All uploads still enter the frequency count. |
| case_periods.csv | One case per sample selected for the highest minimum upload count across six fully measured periods, at least three uploads each, distinct volumes for each pair. Ties are resolved by channel ID. Both cases stay inside their original samples. |

See report pages 14–18 and slides 6–7 and 23–27. The live [within-channel explorer](https://yahiany04.github.io/youtube-engagement-study/#schedule) uses numerical summaries only. To reproduce the charts, run the included analysis offline. The live website is optional.

## Comparing measures and checking missing data

Read report pages 12–13 or open [Compare measures](https://yahiany04.github.io/youtube-engagement-study/#measures). The dashboard is optional. All estimates are included here and rebuild offline.

The primary outcomes remain the paired median gap and the correlation between weekly uploads and mean engagement. For the exploratory comparisons in src/sensitivity.py, every formula uses the same complete videos. The four formulas count both interactions once, give comments two points, or isolate likes or comments. The double weight is an assumption. It has no calibrated interpretation as the value of a comment. The descriptive alternative results are separate from the original test families. Report page 8 uses each component wherever available. Page 12 holds both counts available throughout the comparison.

| Evidence in results/ | Contents |
|---|---|
| measure_duration.csv | 48 comparisons of channel gaps by cutoff, summary and interaction definition |
| measure_frequency.csv | 16 descriptive Spearman correlations across channels |
| interaction_audit.csv | Complete counts, missingness by type, most affected channel and like share |
| quality_checks.csv | Primary analysis, fully measured channels, exclusion of the channel with the most missing rates, and a check withholding flagged rates |
| rate_flags.csv | Two follow-up records with more likes than views. The original values stay available for audit. |

One channel contributed 510 of 897 missing rates in the original sample. In the follow-up another contributed 396 of 508. Their omission is a diagnostic, as is restricting the data to fully measured channels. No missing engagement was imputed. A separate run of the follow-up withholds two questionable rates and keeps the upload counts unchanged. The script validates the new outputs using independent calculations with the Python standard library. The conventional 95% intervals in the study describe sampling variability conditional on the sample and do not correct selection or measurement bias.
