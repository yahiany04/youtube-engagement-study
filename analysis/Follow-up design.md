# Independent follow-up design

The original API snapshot and its estimates stay fixed. This plan uses only baseline counts to choose groups. Public video statistics are unnecessary for selection.

Use the same 60 bilingual keyword searches, topic order, subscriber thresholds, first-match assignment, publication dates, uploads playlists and exclusion of videos with live-stream metadata. Exclude every channel on the original 300-candidate list. Keep language and topic as search labels, without claiming a fresh manual classification. Exclude hidden subscribers and channels below 10,000. Order each eligible candidate list by channel ID before seeded sampling with 322.

Draw up to three new channels per group, increasing to six for groups with fewer than five measurable channels in the baseline. Draw without replacement. Keep shortfalls visible. Do not replace channels based on outcomes or significance. Collect the new sample on one UTC date with the YouTube Data API v3. Use no private account data or paid resources. Cache completed pages locally for retries. Stop when quota or request limits are reached. Document incomplete collection.

Compare within-channel short minus long medians at one and five minutes with at least five measurable uploads per side. For channels with ten or more eligible uploads and at least one measurable rate, compare all uploads per week with mean engagement using Spearman correlation. Use 95% channel bootstrap intervals. Report these estimates separately, since the sampling design and day of measurement differ. Interpret discrepancies as uncertainty about replication.
