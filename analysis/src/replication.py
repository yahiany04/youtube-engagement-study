"""Independent YouTube draw. Never pool its counts with the earlier snapshot."""
from io import BytesIO
import json
from zipfile import ZipFile
import random
import pandas as pd
import numpy as np
from scipy.stats import spearmanr
from statsmodels.stats.multitest import multipletests
from .prepare import DATA, ID, WEEKS, clean, save, require, validate_ids
from .analysis import paired, summarize, boot_rho

OBSERVED = '2026-12-26'


def replication(original,decisions):
    with ZipFile(DATA/'replication.zip') as z:
        def table(filename):
            return pd.read_csv(BytesIO(z.read(filename)),keep_default_na=False)
        selected=table('channels.csv')
        pool=table('pool.csv')
        design=table('design.csv')
        require(len(selected)==108 and selected[ID].is_unique and pool[ID].is_unique,'Selection count')
        require(not set(pool[ID]).intersection(decisions[ID]),'Original candidate repeated')
        require(set(z.namelist())=={'pool.csv','design.csv','channels.csv'} |
                {'cache/'+k+'.json' for k in selected[ID]},'Incomplete replication cache')
        rng=random.Random(322)
        ids=[]
        for row in design.itertuples():
            eligible=pool[(pool.language==row.language)&(pool.category==row.category)&(pool.tier==row.tier)]
            counts=decisions[(decisions.language==row.language)&(decisions.category==row.category)&
                             (decisions.tier==row.tier)].measurable.gt(0).sum()
            require(counts==row.original_q2 and row.target==(6 if counts<5 else 3),'Design mismatch')
            require(len(eligible)==row.pool and row.selected==min(row.pool,row.target),'Pool mismatch')
            ids.extend(rng.sample(sorted(eligible[ID]),row.selected))
        require(ids==list(selected[ID]),'Seeded draw mismatch')
        records=[]
        for ch in selected.to_dict('records'):
            found=json.loads(z.read('cache/'+ch[ID]+'.json'))
            for video in found:
                require(all(str(video[f])==str(ch[f]) for f in
                     [ID,'channel_name','language','category','tier','subscribers']),'Metadata mismatch')
            records.extend(found)
    raw=pd.DataFrame(records)
    validate_ids(raw.video_id)
    require(not set(raw.video_id).intersection(original.video_id),'Repeated baseline video')
    require(raw.collected_on.eq(OBSERVED).all(),'Wrong follow-up date')
    good=(pd.to_numeric(raw.views,errors='coerce').gt(0) & raw.duration_sec.gt(0))
    save(raw[~good],'replication_exclusions')
    v=clean(raw[good],snapshot=OBSERVED)
    v['eligible']=v.groupby(ID).video_id.transform('size')>=10
    v.to_csv(DATA/'replication_videos.csv',index=False,encoding='utf-8-sig',lineterminator='\n')
    totals=v.groupby(ID).agg(uploads=('video_id','size'),valid=('engagement','count'),
                            mean_pct=('engagement_pct','mean'))
    ch=selected.set_index(ID)[['language','category','tier','subscribers']].join(totals)
    ch['retrieved']=raw.groupby(ID).size().reindex(ch.index,fill_value=0)
    ch[['uploads','valid']]=ch[['uploads','valid']].fillna(0).astype(int)
    ch['per_week']=ch.uploads/WEEKS
    ch['eligible']=ch.uploads>=10
    ch['q2']=ch.eligible & ch.valid.gt(0)
    save(ch,'replication_channels',True)
    coverage=ch.groupby(['language','category','tier']).agg(eligible=('eligible','sum'),q2=('q2','sum'))
    save(design.merge(coverage.reset_index(),on=['language','category','tier'],validate='1:1'),'replication_strata')
    d=v.loc[v.eligible]
    rng=np.random.default_rng(32226)
    pairsets=[paired(d,k) for k in [60,300]]
    save(pd.concat([a.assign(seconds=k) for a,k in zip(pairsets,[60,300])]),'replication_pairs',True)
    rows=pd.DataFrame([summarize(a,k,'replication',rng) for a,k in zip(pairsets,[60,300])])
    for f in ['sign_p','wilcoxon_p']:
        rows[f+'_holm']=multipletests(rows[f],method='holm')[1]
    save(rows,'replication_duration')
    measured=ch[ch.q2].sort_index()
    rho,p=spearmanr(measured.per_week,measured.mean_pct)
    low,high=boot_rho(measured,rng)
    # Diagnostics following inspection of the concentration of uploads.
    diag=[]
    for label,sub in [('omit busiest',measured.drop(measured.uploads.idxmax())),
                      ('at least 10 complete',measured[measured.valid>=10]),
                      ('omit top three',measured.drop(measured.nlargest(3,'uploads').index))]:
        sr,sp=spearmanr(sub.per_week,sub.mean_pct)
        diag.append(dict(check=label,n=len(sub),rho=sr,p=sp))
    save(pd.DataFrame(diag),'replication_checks')
    report=dict(date=OBSERVED,pool=len(pool),sample=len(ch),retrieved=len(raw),
            invalid=int((~good).sum()),under_minimum=int((~ch.eligible).sum()),
            included=int(ch.eligible.sum()),busiest=int(ch.uploads.max()),videos=len(d),valid=int(d.engagement.count()),
            missing=int(d.engagement.isna().sum()),measurable=len(measured),
            rho=rho,p=p,low=low,high=high)
    save(pd.DataFrame([report]),'replication_frequency')
    print('Separate follow-up',report)
