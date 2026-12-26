# Data dictionary and analysis conventions

## Source and units

The snapshot contains channels.csv and a cache of 206 JSON lists of video observations created by the collector. Each JSON is named by channel ID. These are selected public API fields. Raw search result pages were not preserved. The primary export data/videos.csv contains a row per eligible video. data/videos_clean.csv adds derived variables. data/low_upload_supplement.csv contains 50 distinct additional uploads by 12 other reviewed channels. All three use the same UTC collection date.

| Field | Meaning |
|---|---|
| channel_id, video_id | Text identifiers. Video IDs have 11 characters including legal hyphens and underscores. |
| channel_name, title | Public channel and video titles as supplied. Treat as literal Unicode text. |
| keep, url, uploads_playlist | Stored y/n inclusion decision, channel address and uploads playlist ID in the original candidate list. |
| category, language | Reviewed topic and Arabic or English search group. A video can differ from its group. |
| subscribers, tier | Public subscriber count at selection. Small covers 10,000–99,999. Medium covers 100,000–1,000,000. Large exceeds 1,000,000. |
| published_at, collected_on | UTC publication timestamp and UTC calendar date for the count snapshot. |
| duration_sec, duration_min | Positive elapsed seconds and their equivalent in minutes. |
| views, likes, comments | Public counts. Views must be positive. Blank interactions mean unavailable. A recorded zero is valid. |
| age_days | Completed days from publication to the start of the collection date, a proxy for exposure time. |
| format | Short denotes up to and including 300 seconds. Long means over 300. This split is independent of platform format labels. |
| engagement, engagement_pct | Sum of likes and comments divided by views, and 100 times that ratio. Both counts must be available. This is an interaction rate and can include multiple actions by one viewer. |
| likes_pct, comments_pct | Each interaction count divided by views and multiplied by 100. Calculated where that count exists. |

## Selection and diagnostics

The decision table records each candidate's cache size, eligibility and measurable rates. A blank cache size means no collection. Twelve channels had fewer than ten uploads. Group counts in sampling_strata.csv follow the stages candidates, kept, eligible and q2. Coverage uses eligible channels. Missingness counts can overlap when both interactions are unavailable. Outlier flags use a value below Q1 − 1.5 × IQR or above Q3 + 1.5 × IQR, with IQR equal to the upper minus lower quartile. Flagged observations stay in the sample.

## Channel summaries

| Field | Definition |
|---|---|
| uploads, valid | All eligible uploads and the subset with observable combined engagement. |
| mean_pct, median_pct | Unweighted arithmetic mean and median of measurable video percentages in the channel. |
| weighted_pct | 100 times total interactions divided by total views on the same complete videos. |
| per_week, doublings | Uploads divided by 176/7 weeks and the base-two logarithm of that frequency. |
| gap_cv, group | Sample standard deviation divided by mean elapsed seconds between successive uploads. Lower values mean more regular spacing. The three equal-sized groups each contain 64 measurable channels, ordered by gap_cv. |
| short_share, missing_pct | Proportion at or below five minutes on a 0–1 scale and percentage of uploads without engagement. |
| log_subs, log_freq, mean_age | Base-ten logarithms of subscribers and posting frequency, and arithmetic mean age in days. |
| original_sample, min_uploads | Whether the channel passes the ten-upload rule and the required upload count in each sensitivity run. |

## Comparisons and uncertainty

- For each cutoff in seconds, short_n and long_n are counts of usable videos at or below the boundary and above it. short_pct and long_pct are their medians. delta_pp subtracts the latter from the former. Positive values favor shorter videos. Each side requires at least five usable videos. The fixed cohort is eligible at all four cutoffs.
- The seven duration bins include their upper limits. Each band first uses a channel median, then the median across contributors. The language-specific correlations require at least ten complete rows in each channel and band with variation in both variables.
- In cutoffs.csv, higher, lower and ties count directions. median_pp and mean_pp summarize channel differences. Low and high are pointwise 95% percentile limits from 10,000 channel resamples. Sign tests omit ties. Signed-rank and sign tests have separate Holm families across eight cutoff comparisons. The component and exclusion checks are exploratory.
- Frequency uses each measurable channel once. Spearman rho uses midranks for ties. Resampling redraws paired channels and recomputes ranks. The main generator uses seed 322. Supplemental runs use 2800 plus the minimum upload count. The ten-upload baseline reuses its main limits.
- Kruskal–Wallis H compares rank distributions of independent groups. Pairwise Mann–Whitney tests use Holm adjustment within each set of three comparisons per outcome. Group percentages are medians of the named channel outcome. A difference in ranks need not be a pure location shift.
- In model tables, estimate, se, low, high, p, n and r2 are coefficient, standard error, 95% interval endpoints, p-value, observations and model R². The primary channel model is in percentage points per doubling. Log models use the natural log of one plus the outcome percentage. The grouped model compares each extreme with the middle third. Fixed-effects output omits the channel indicators. Cook’s distance, leverage and leave-one-out rank correlations and slopes appear in influence.csv.
- Tests of correlation, paired differences and coefficients are two-sided. Kruskal–Wallis uses its upper-tail reference distribution. Intervals describe sampling uncertainty conditional on the study design. They cannot correct selection bias, missing counts or confounding.

## Independent collection on 26 December 2026

The follow-up uses the same field definitions. data/replication.zip includes the filtered search pool, the seeded selection, design counts and a separate JSON file per selected channel. Its download script uses the first matching query group with no manual post-selection relabeling. The replication_videos.csv table retains positive-view, positive-duration rows including below-minimum channels. Restrict to eligible = True to reproduce reported video totals.

- replication_channels records retrieved rows, cleaned upload counts, measurable outcomes and the eligible and q2 flags. replication_exclusions records unusable rows, if any.
- replication_strata shows original_q2, target, pool, selected, eligible and q2 by search cell. Eligibility requires at least ten valid uploads. Q2 additionally requires at least one complete rate.
- replication_duration and replication_pairs repeat the original definitions at 60 and 300 seconds, with independent Holm adjustments across these two cutoffs per test family. The seeded generator uses 32226 for both duration comparisons followed by the paired rank bootstrap.
- replication_frequency records the dated draw, exclusions, busiest channel upload count, Q2 correlation and percentile limits. replication_checks compares restrictions based on upload volume and observable rates. All diagnostic restrictions are exploratory.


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

## Alternative definitions and data quality

The sample field distinguishes original and followup. Each uses the ten-upload rule. Definitions are applied only to videos with both statistics for like-for-like comparison in measure_duration.csv, measure_frequency.csv.

| Field | Meaning |
|---|---|
| metric | standard = 100 × (likes + comments) / views. double = 100 × (likes + 2 × comments) / views. likes and comments measure that single count per 100 views. |
| stat | Mean or median inside each duration group for the duration question, or across the measurable videos of each channel for frequency. |
| seconds | Duration cutoff, inclusive on the shorter side. |
| pairs, higher, lower, ties | Creators with at least five complete videos per side, followed by the signs of their shorter minus longer differences. |
| gap, mean_gap | Median and arithmetic mean across paired channel differences. All differences are per 100 views. The double metric uses weighted points. |
| rho | Spearman rank correlation of each channel’s upload rate with its chosen engagement summary. |
| like_share | Total likes as a percentage of all likes plus comments across complete uploads in a sample. |
| primary, complete_channels, omit_top_missing, mask_flags | Quality checks using the full sample, completely measured creators, all except the creator with the most missing records, or all uploads with flagged interaction rates withheld. |
| unavailable, short_pct, long_pct | Number of unavailable rates and percentages unavailable within duration groups in each check. Withheld rates count as unavailable in the masking check only. |
| gap_1, gap_5 | Median paired differences at one and five minutes. |
| score in rate_flags.csv | Original combined interactions per 100 views, preserved for audit. The flag is based on likes exceeding views. |
