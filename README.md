# Playback · YouTube engagement

[Open the interactive dashboard](https://yahiany04.github.io/youtube-engagement-study/)

How do video length and posting frequency relate to likes and comments per view? This CSCI322 Team 28 project compares two independent samples of YouTube channels. The dashboard works in a browser with no installation, account, tracking or live API requests.

| Study measure | Original sample | Follow-up |
| --- | ---: | ---: |
| Eligible channels | 194 | 106 |
| Eligible uploads | 24,388 | 25,988 |
| Uploads with complete rates | 23,491 | 25,480 |
| Median gap at 1 minute | −0.503 pp | −0.313 pp |
| Median gap at 5 minutes | +0.438 pp | +0.355 pp |
| Posting frequency and mean engagement, Spearman ρ | −0.007 | −0.077 |

Open **[Compare](https://yahiany04.github.io/youtube-engagement-study/#measures)** to switch between mean and median, equal and double comment weights, likes and comments. Each definition uses the same complete videos. The chart reports the median across creators of their shorter minus longer differences. A comment weight of two is illustrative. The combined measures show no clear frequency trend. Comments alone gave more negative correlations, an exploratory finding. The quality table uses the primary measures regardless of the controls. The separate Erza3 case also supports a mean/median switch. Compare exports both samples and the named example for the chosen settings.

Open **Video length** and switch between one and five minutes. In the original sample, select the same 61 channels to see whether the direction changes even when the set of creators stays fixed. In **Posting frequency**, each dot represents one channel. The Methods page explains the samples and exports their summary estimates together.

## How to interpret the data

Engagement is 100 × (likes + comments) / views. Gaps are shorter minus longer median engagement in percentage points within each channel, summarized across paired channels. The sign reverses between one and five minutes. Neither sample shows a clear monotonic relationship between posting frequency and average engagement. These are associations in selected channels. No causal effect or universally optimal schedule can be inferred.

Public uploads cover 1 June through 23 November 2026 UTC. Counts were collected separately on 24 and 26 December 2026 with the [YouTube Data API v3](https://developers.google.com/youtube/v3/getting-started). The named Erza3 example is separate from both samples.

## Run locally

Download or clone this repository and open index.html. Alternatively, run `python -m http.server 8000` in the repository folder, then open http://localhost:8000.

The site uses plain HTML, CSS, JavaScript and SVG. The bundled study.js contains published estimates and numerical summaries by channel without IDs or names. It does not include student records, API keys or raw video data. The dashboard is a dated research snapshot.

## Updating the dashboard

Team members with the separate analysis package can run `python tools/build.py PATH_TO_RESULTS` to regenerate study.js from its result tables. This checks the paired counts, median differences and frequency sample sizes. The published site runs independently of that package. GitHub Pages serves the root of the main branch.

Display and interface typography use Bricolage Grotesque and DM Sans. See [font licenses](fonts/NOTICES.txt).
