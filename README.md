# Playback · YouTube engagement

[Open the interactive dashboard](https://yahiany04.github.io/youtube-engagement-study/)

[Report (PDF)](publications/Playback-report.pdf) · [Presentation (PowerPoint)](publications/Playback-presentation.pptx) · [Analysis code](analysis/) · [16 figures](analysis/figures/) · [Study tables](analysis/results/)

How do video length and posting frequency relate to likes and comments per view? This CSCI322 Team 28 project compares two independent samples of YouTube channels. The dashboard works in a browser with no installation, account, tracking or live API requests.

| Study measure | Original sample | Follow-up |
| --- | ---: | ---: |
| Eligible channels | 194 | 106 |
| Eligible uploads | 24,388 | 25,988 |
| Uploads with complete rates | 23,491 | 25,480 |
| Median gap at 1 minute | −0.503 pp | −0.313 pp |
| Median gap at 5 minutes | +0.438 pp | +0.355 pp |
| Posting frequency and mean engagement, Spearman ρ | −0.007 | −0.077 |

Explore **[Inside a channel](https://yahiany04.github.io/youtube-engagement-study/#schedule)** to change the timing rules, inspect ranked changes and choose a pair in either six-period example. All comparisons are observational. The two cases were selected for coverage from the existing samples. The interactive dashboard uses numerical summaries. The report and slides identify the two public case studies and omit student names and IDs.

In **Compare**, vary the summary and interaction weights on the same videos. The main analysis uses medians for duration and arithmetic means for posting frequency. Double weighting is exploratory.

Open **Video length** and switch between one and five minutes. In the original sample, select the same 61 channels to see whether the direction changes even when the set of creators stays fixed. In **Posting frequency**, each dot represents one channel. The Methods page explains the samples and exports their summary estimates together.

## How to interpret the data

Engagement is 100 × (likes + comments) / views. Gaps are shorter minus longer median engagement in percentage points within each channel, summarized across paired channels. The sign reverses between one and five minutes. Neither sample shows a clear monotonic relationship between posting frequency and average engagement. These are associations in selected channels. No causal effect or universally optimal schedule can be inferred.


## Run locally

Download or clone this repository and open index.html. Alternatively, run `python -m http.server 8000` in the repository folder, then open http://localhost:8000.

The site uses plain HTML, CSS, JavaScript and SVG. The bundled study.js contains published estimates and numerical summaries by channel without IDs or names. It does not include student records, API keys or raw video data. The dashboard is a dated research snapshot.

## Updating the dashboard

Run **python tools/build.py analysis/results** at the repository root to regenerate study.js from the published tables. The builder checks sample sizes, paired comparisons and period estimates. The site works offline. GitHub Pages serves the root of the main branch.

## Analysis and data access

The [analysis folder](analysis/) contains the Python collectors, cleaning, statistical analysis, validation code, figures and selected results. The dashboard rebuild works from the public tables alone. A full rerun from individual uploads requires the two original API archives included in the local course package. Raw records, credentials and student details stay outside this repository.

Display and interface typography use Bricolage Grotesque and DM Sans. See [font licenses](fonts/NOTICES.txt).
