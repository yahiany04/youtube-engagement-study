"""Rebuild the original collector's table before any filtering or transformation."""
from pathlib import Path
from io import TextIOWrapper
from zipfile import ZipFile
import csv
import json
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA, RES, FIG = (ROOT / s for s in ('data', 'results', 'figures'))
START, END = pd.to_datetime(['2026-06-01', '2026-11-24'], utc=True)
WEEKS = (END - START).days / 7
SNAPSHOT = '2026-12-24'
ID = 'channel_id'


def require(condition, message):
    if not condition:
        raise ValueError(message)


def save(df, filename, index=False):
    df.to_csv(RES / (filename + '.csv'), index=index, float_format='%.12g',
              encoding='utf-8-sig', lineterminator='\n')


def validate_ids(ids):
    """Check before any deduplication. A hyphen is a legal first character."""
    invalid = ~ids.astype('string').str.fullmatch(r'[A-Za-z0-9_-]{11}', na=False)
    require(not invalid.any(), f'{invalid.sum()} invalid video IDs. Restore from JSON before analysis.')
    require(ids.is_unique, 'Duplicate video IDs. Investigate conflicts before merging.')


def clean(raw,snapshot=SNAPSHOT):
    d = raw.copy()
    validate_ids(d.video_id)
    for k in ['views', 'likes', 'comments', 'duration_sec', 'subscribers']:
        x = pd.to_numeric(d[k].replace('', np.nan), errors='raise')
        require((x.dropna().ge(0) & x.dropna().mod(1).eq(0)).all(), 'Invalid count in '+k)
        if k not in ('comments','likes'):
            require(x.notna().all() and x.gt(0).all(), 'Missing or zero '+k)
        d[k] = x
    published = pd.to_datetime(d.published_at, utc=True, errors='raise')
    require(((published >= START) & (published < END)).all(), 'Publication outside study window')
    require(d.collected_on.eq(snapshot).all(), 'Mixed snapshot dates')
    d['age_days'] = (pd.to_datetime(d.collected_on, utc=True) - published).dt.days
    d['duration_min'] = d.duration_sec / 60
    d['format'] = np.where(d.duration_sec <= 300, 'short', 'long')
    d['engagement'] = (d.likes + d.comments) / d.views
    d['engagement_pct'] = d.engagement * 100
    d['likes_pct'] = 100 * d.likes / d.views
    d['comments_pct'] = 100 * d.comments / d.views
    return d


def rebuild():
    for folder in [RES, FIG]:
        folder.mkdir(exist_ok=True)
    records, decisions = [], []
    with ZipFile(DATA / 'snapshot.zip') as z:
        with TextIOWrapper(z.open('channels.csv'), encoding='utf-8-sig', newline='') as f:
            channels = list(csv.DictReader(f))
        require(len({r[ID] for r in channels}) == len(channels), 'Repeated candidate channel')
        keys = {'cache/'+r[ID]+'.json' for r in channels if r['keep']=='y'}
        require(set(z.namelist()) == keys | {'channels.csv'}, 'Cache and keep flags differ')
        for ch in channels:
            require(ch['keep'] in ('y','n'), 'Unexpected keep flag')
            subs = int(ch['subscribers'])
            tier = 'small' if subs < 100000 else ('medium' if subs <= 1000000 else 'large')
            require(subs >= 10000 and tier == ch['tier'], 'Check subscriber tier')
            items = None
            if ch['keep']=='y':
                items = json.loads(z.read('cache/'+ch[ID]+'.json'))
                for row in items:
                    for field in [ID,'channel_name','category','language','tier','subscribers']:
                        require(str(row[field]) == ch[field], f'Metadata mismatch in {field} on {ch[ID]}')
                if len(items) >= 10:
                    records.extend(items)
            status = ('keep=n, reason undocumented' if items is None else
                      'fewer than 10 uploads' if len(items)<10 else 'included')
            decisions.append({k: ch[k] for k in (ID,'category','language','tier','keep')} |
                             {'cached': None if items is None else len(items), 'decision':status})
    raw = pd.DataFrame(records)
    d = clean(raw)
    # Never overwrite a user-modified canonical export silently.
    path = DATA/'videos.csv'
    if path.exists():
        old = pd.read_csv(path, dtype=str, keep_default_na=False)
        validate_ids(old.video_id)
        require(old.equals(raw.astype(str)), 'videos.csv differs from cache. Move it aside to regenerate.')
    else:
        raw.to_csv(path,index=False,encoding='utf-8-sig',lineterminator='\r\n')
    d.to_csv(DATA/'videos_clean.csv',index=False,encoding='utf-8-sig',lineterminator='\n')
    decisions = pd.DataFrame(decisions)
    valid = d.groupby(ID).engagement.count()
    decisions['measurable'] = decisions[ID].map(valid)
    save(decisions,'channel_decisions')
    save(decisions.groupby(['language','category','tier']).agg(
        candidates=(ID,'size'), kept=('keep',lambda s:s.eq('y').sum()),
        eligible=('decision',lambda s:s.eq('included').sum()),
        q2=('measurable',lambda s:s.gt(0).sum())).reset_index(),'sampling_strata')
    rows=[]
    for key in ['format','language','tier','category',None]:
        for name,g in d.groupby(key) if key else [('all',d)]:
            rows.append(dict(group=key or 'total', label=name, videos=len(g), channels=g[ID].nunique(),
                        no_likes=g.likes.isna().sum(), no_comments=g.comments.isna().sum(),
                        both_missing=(g.likes.isna() & g.comments.isna()).sum(),
                        missing=g.engagement.isna().sum(), valid=g.engagement.count(),
                        missing_pct=100*g.engagement.isna().mean()))
    save(pd.DataFrame(rows),'missingness')
    save(d[['views','duration_sec','age_days','likes','comments','engagement_pct']].describe(
        percentiles=[.01,.25,.5,.75,.95,.99]).T,'distributions',True)
    save(d.groupby(['category','language']).agg(channels=(ID,'nunique'),videos=(ID,'size'),
            measurable=('engagement','count')).reset_index(),'coverage')
    return d, decisions
