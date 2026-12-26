"""Additional checks adapted from the team's extra_checks.py, plus low-upload coverage."""
import itertools
import json
from zipfile import ZipFile
import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu, spearmanr, wilcoxon
from statsmodels.stats.multitest import multipletests
import statsmodels.formula.api as smf
from .prepare import DATA, RES, ID, WEEKS, clean, validate_ids, require, save
from .analysis import fit_rows, boot_rho

GROUPS = ['regular','middle','irregular']


def extend_sample(d, decisions):
    """Sensitivity only. Include all retained channels, then vary the upload minimum."""
    small = decisions.loc[decisions.cached.lt(10), ID]
    with ZipFile(DATA/'snapshot.zip') as z:
        records = [r for k in small for r in json.loads(z.read('cache/'+k+'.json'))]
    extra = clean(pd.DataFrame(records))
    combined = pd.concat([d,extra],ignore_index=True)
    validate_ids(combined.video_id)
    require(len(extra)==50 and extra[ID].nunique()==12,'Review supplement counts')
    extra.to_csv(DATA/'low_upload_supplement.csv',index=False,encoding='utf-8-sig',lineterminator='\n')
    channels = combined.groupby(ID).agg(uploads=(ID,'size'),valid=('engagement','count'),
        mean_pct=('engagement_pct','mean'),language=('language','first'),
        tier=('tier','first'),category=('category','first'))
    channels['per_week'] = channels.uploads / WEEKS
    channels['original_sample'] = channels.uploads >= 10
    save(channels,'expanded_channels',True)
    rows=[]
    for minimum in [10,5,1]:
        sample = channels[channels.uploads>=minimum]
        measured = sample[sample.valid>0]
        rho,p = spearmanr(measured.per_week,measured.mean_pct)
        if minimum == 10:
            base = pd.read_csv(RES/'frequency_checks.csv').iloc[0]
            lo,hi=base.low,base.high
        else:
            lo,hi=boot_rho(measured,np.random.default_rng(2800+minimum))
        rows.append(dict(min_uploads=minimum,channels=len(sample),videos=sample.uploads.sum(),
                         valid_rates=sample.valid.sum(),q2=len(measured),rho=rho,p=p,low=lo,high=hi))
    save(pd.DataFrame(rows),'expanded_frequency')


def consistency(c):
    """Explore spacing separately from posting volume. Compare three disjoint thirds."""
    c=c.copy()
    require(c.gap_cv.is_unique,'Define a tie policy before grouping equal CVs')
    c['group']=pd.qcut(c.gap_cv,3,labels=GROUPS).astype(str)
    save(c[['gap_cv','group','mean_pct','median_pct','per_week']],'spacing_channels',True)
    tests,contrasts,models=[],[],[]
    for outcome in ['mean_pct','median_pct']:
        groups=[c[c.group==k][outcome] for k in GROUPS]
        h,p=kruskal(*groups)
        rho,rp=spearmanr(c.gap_cv,c[outcome])
        ix=list(itertools.combinations(range(3),2))
        ps=[mannwhitneyu(groups[i],groups[j],alternative='two-sided').pvalue for i,j in ix]
        for (i,j),raw,adj in zip(ix,ps,multipletests(ps,method='holm')[1]):
            contrasts.append(dict(outcome=outcome,first=GROUPS[i],second=GROUPS[j],
                    p=raw,holm_p=adj,median_difference_pp=groups[i].median()-groups[j].median()))
        fit=smf.ols(f"np.log1p({outcome}) ~ C(group, Treatment('middle')) + log_freq + "
                    "log_subs + short_share + C(category) + C(language)",data=c).fit(cov_type='HC3')
        models.extend(fit_rows(fit,outcome))
        tests.append(dict(outcome=outcome,n=len(c),n_per_group=len(groups[0]),rho=rho,
                    spearman_p=rp,H=h,kruskal_p=p,r2=fit.rsquared,
                    **{name+'_pct':g.median() for name,g in zip(GROUPS,groups)}))
    for records,name in [(tests,'spacing_tests'),(contrasts,'spacing_contrasts'),(models,'spacing_models')]:
        save(pd.DataFrame(records),name)
    return c


def diagnostics(d):
    rows=[]
    for name in ('duration_sec','views','engagement_pct'):
        x=d[name].dropna()
        a,b=x.quantile([.25,.75])
        flags=~x.between(a-1.5*(b-a),b+1.5*(b-a))
        rows.append(dict(metric=name,n=len(x),q1=a,q3=b,flagged=flags.sum(),percent=100*flags.mean()))
    save(pd.DataFrame(rows),'outlier_flags')
    v=d.dropna(subset=['engagement'])
    limits=v.engagement.quantile([.01,.99])
    rows=[]
    for check,w in [('all',v),('trim engagement tails',v[v.engagement.between(*limits)]),
                    ('exclude over 12 hours',v[v.duration_sec<=43200])]:
        family=[]
        for (lang,fmt),g in w.groupby(['language','format']):
            corrs=[spearmanr(z.duration_sec,z.engagement).statistic for _,z in g.groupby(ID)
                   if len(z)>=10 and z.duration_sec.nunique()>1 and z.engagement.nunique()>1]
            family.append(dict(check=check,language=lang,format=fmt,n=len(corrs),
                     pooled_rho=spearmanr(g.duration_sec,g.engagement).statistic,
                     median_rho=np.median(corrs),p=wilcoxon(corrs).pvalue))
        for row,adj in zip(family,multipletests([a['p'] for a in family],method='holm')[1]):
            rows.append(dict(row,holm_p=adj))
    save(pd.DataFrame(rows),'duration_correlations')


def additional(d,decisions,c):
    extend_sample(d,decisions)
    diagnostics(d)
    return consistency(c)
