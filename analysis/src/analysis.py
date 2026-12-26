"""Channel-level estimands for Project 9. All rate differences use percentage points."""
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr, wilcoxon, rankdata, binomtest, skew
from statsmodels.stats.multitest import multipletests
import statsmodels.formula.api as smf
from .prepare import ID, RES, WEEKS, save, require

CUTS = (60, 180, 300, 600)
BOOT = 10000


def paired(d, cutoff, outcome='engagement_pct'):
    g = d.dropna(subset=[outcome]).copy()
    g['short'] = g.duration_sec <= cutoff
    pairs = g.groupby([ID,'short'])[outcome].agg(['size','median']).unstack()
    kept = pairs.loc[pairs['size'].fillna(0).min(axis=1)>=5]
    out = pd.DataFrame(index=kept.index)
    for side, label in [(True,'short'),(False,'long')]:
        out[label+'_n'] = kept['size'][side].astype(int)
        out[label+'_pct'] = kept['median'][side]
    out['delta_pp'] = out.short_pct - out.long_pct
    return out


def summarize(pairs, cutoff, cohort, rng):
    x = pairs.delta_pp.to_numpy()
    lo,hi = np.percentile(np.median(rng.choice(x,(BOOT,len(x))),axis=1),[2.5,97.5])
    pos, neg = int((x>0).sum()),int((x<0).sum())
    return dict(cohort=cohort,seconds=cutoff,n=len(x),higher=pos,lower=neg,ties=len(x)-pos-neg,
        median_pp=np.median(x),low=lo,high=hi,mean_pp=x.mean(),skew=skew(x,bias=False),
        sign_p=binomtest(pos,pos+neg).pvalue,wilcoxon_p=wilcoxon(x,alternative='two-sided').pvalue)


def fit_rows(model, label):
    ci = model.conf_int()
    return [dict(model=label,term=k,estimate=model.params[k],se=model.bse[k],p=model.pvalues[k],
                 low=ci.loc[k,0],high=ci.loc[k,1],n=int(model.nobs),r2=model.rsquared)
            for k in model.params.index]


def question_one(d, rng):
    groups = {k:paired(d,k) for k in CUTS}
    fixed = sorted(set.intersection(*(set(g.index) for g in groups.values())))
    tables = []
    for name in ('eligible','fixed'):
        for k,g in groups.items():
            tables.append(summarize(g if name=='eligible' else g.loc[fixed], k, name, rng))
    cut = pd.DataFrame(tables)
    # Four cutoffs x two channel sets form one exploratory family for each test.
    for field in ('sign_p','wilcoxon_p'):
        cut[field+'_holm'] = multipletests(cut[field],method='holm')[1]
    save(cut,'cutoffs')
    save(pd.concat([g.assign(seconds=k,fixed=g.index.isin(fixed)) for k,g in groups.items()]),
         'paired_channels',True)
    checks=[]
    for label,sub,col in [
        ('likes only',d,'likes_pct'),('comments only',d,'comments_pct'),
        ('views at least 100',d[d.views>=100],'engagement_pct'),
        ('duration at most 12h',d[d.duration_sec<=43200],'engagement_pct'),
        ('complete channels',d[d.groupby(ID).engagement.transform('count')==
                                 d.groupby(ID).engagement.transform('size')],'engagement_pct')]:
        checks.append(summarize(paired(sub,300,col),300,label,rng))
    save(pd.DataFrame(checks),'q1_checks')
    v = d.dropna(subset=['engagement']).copy()
    v['band'] = pd.cut(v.duration_sec,[0,60,180,300,600,1200,3600,np.inf],
        labels=['<=1','1-3','3-5','5-10','10-20','20-60','>60'])
    med = v.groupby(['band',ID],observed=True).engagement_pct.median()
    bins = med.groupby(level=0,observed=True).agg(channels='size',median_pct='median')
    bins['videos']=v.band.value_counts()
    save(bins,'duration_bins',True)
    # Reproduce the original pooled interaction model, then isolate within-channel variation.
    v['log_eng'] = np.log1p(v.engagement_pct)
    v['log_dur'] = np.log10(v.duration_sec)
    v['log_subs'] = np.log10(v.subscribers)
    base = smf.ols('log_eng ~ log_dur * C(format) + age_days + log_subs + C(category) + C(language)',
                   data=v).fit(cov_type='cluster',cov_kwds={'groups':pd.factorize(v[ID])[0]})
    w = v.loc[v[ID].isin(groups[300].index)].copy()
    w['short'] = (w.duration_sec<=300).astype(float)
    weights = 1/w.groupby(ID).video_id.transform('size')
    # Each channel has unit total weight. The adjusted mean contrast differs from paired medians.
    fe = smf.wls('engagement_pct ~ short + age_days + C(channel_id)',data=w,weights=weights).fit(
        cov_type='cluster',cov_kwds={'groups':pd.factorize(w[ID])[0]},use_t=True)
    models = fit_rows(base,'original pooled log model') + [
        r for r in fit_rows(fe,'channel fixed effects, equal total weights') if r['term'] in ('short','age_days')]
    save(pd.DataFrame(models),'q1_models')
    return groups[300],cut,bins


def gaps(times):
    secs=times.sort_values().diff().dt.total_seconds().dropna()
    return secs.std()/secs.mean()


def channel_table(d):
    v=d.assign(published=pd.to_datetime(d.published_at,utc=True))
    c=v.groupby(ID).agg(uploads=('video_id','size'), valid=('engagement','count'),
        mean_pct=('engagement_pct','mean'), median_pct=('engagement_pct','median'),
        subscribers=('subscribers','first'), language=('language','first'),category=('category','first'),
        tier=('tier','first'), short_share=('format',lambda x:x.eq('short').mean()),
        gap_cv=('published',gaps),mean_age=('age_days','mean'))
    c['per_week']=c.uploads/WEEKS
    c['missing_pct']=100*(1-c.valid/c.uploads)
    measured=v.dropna(subset=['engagement'])
    sums=measured.groupby(ID)[['views','likes','comments']].sum()
    c['weighted_pct']=100*(sums.likes+sums.comments)/sums.views
    c['log_freq']=np.log10(c.per_week)
    c['log_subs']=np.log10(c.subscribers)
    c['doublings']=np.log2(c.per_week)
    return c


def boot_rho(c,rng):
    """Resample paired channels. Re-rank within each draw so all ties get midranks."""
    x,y=c.per_week.to_numpy(),c.mean_pct.to_numpy()
    values=[]
    for _ in range(BOOT//250):
        ix=rng.integers(len(c),size=(250,len(c)))
        u,v=[rankdata(a[ix],axis=1)-(len(c)+1)/2 for a in (x,y)]
        values.extend((u*v).sum(1)/np.sqrt((u*u).sum(1)*(v*v).sum(1)))
    return np.percentile(values,[2.5,97.5])


def question_two(d,rng):
    all_ch = channel_table(d)
    c=all_ch[all_ch.valid>0].copy()
    require(np.isfinite(c[['gap_cv','mean_pct','log_freq','log_subs']]).all().all(),
            'Check undefined gap variation or nonpositive inputs')
    save(all_ch,'channels',True)
    lo,hi=boot_rho(c,rng)
    results=[]
    for name,g,col in [('primary mean',c,'mean_pct'),('original median',c,'median_pct'),
                       ('at least ten rates',c[c.valid>=10],'mean_pct'),
                       ('view weighted',c,'weighted_pct'),
                       ('complete channels',c[c.valid==c.uploads],'mean_pct'),
                       ('omit top three uploaders',c.drop(c.nlargest(3,'uploads').index),'mean_pct')]:
        r,p=spearmanr(g.per_week,g[col])
        results.append(dict(method=name,n=len(g),rho=r,p=p,
                            low=lo if name=='primary mean' else None,high=hi if name=='primary mean' else None))
    save(pd.DataFrame(results),'frequency_checks')
    controls='gap_cv + log_subs + short_share + C(category) + C(language)'
    terms=[]
    for name,outcome in [('original median','median_pct'),('review mean','mean_pct')]:
        fit=smf.ols(f'np.log1p({outcome}) ~ log_freq + '+controls,c).fit(cov_type='HC3')
        terms+=fit_rows(fit,name)
    fit=smf.ols('mean_pct ~ doublings + '+controls,c).fit(cov_type='HC3')
    terms+=fit_rows(fit,'mean percentage points')
    c['centered']=c.doublings-c.doublings.mean()
    curved=smf.ols('mean_pct ~ centered + I(centered**2) + '+controls,c).fit(cov_type='HC3')
    terms+=fit_rows(curved,'quadratic check')
    age=smf.ols('mean_pct ~ doublings + mean_age + '+controls,c).fit(cov_type='HC3')
    terms+=fit_rows(age,'age check')
    save(pd.DataFrame(terms),'q2_models')
    influence=fit.get_influence()
    inf=pd.DataFrame({'cook_d':influence.cooks_distance[0],'leverage':influence.hat_matrix_diag},index=c.index)
    inf['rho_without']=[spearmanr(c.per_week.drop(k),c.mean_pct.drop(k)).statistic for k in c.index]
    inf['beta_without']=influence.params_not_obsi[:,fit.model.exog_names.index('doublings')]
    save(inf,'influence',True)
    diagnostic={'unique_frequencies':c.per_week.nunique(),'tied_channels':int(c.uploads.duplicated(False).sum()),
        'min_loo_rho':inf.rho_without.min(),'max_loo_rho':inf.rho_without.max(),
        'min_loo_slope':inf.beta_without.min(),'max_loo_slope':inf.beta_without.max(),
        'highest_cook':inf.cook_d.max(),'above_4_over_n':int((inf.cook_d>4/len(c)).sum()),
        'age_adjusted_slope':age.params.doublings,'quadratic_p':curved.pvalues['I(centered ** 2)']}
    return c,diagnostic


def run_analysis(d,decisions):
    rng=np.random.default_rng(322)
    pairs,cuts,bins=question_one(d,rng)
    c,diagnostic=question_two(d,rng)
    summary={'candidate_channels':len(decisions),'kept':int(decisions.keep.eq('y').sum()),
      'below_minimum':int(decisions.cached.lt(10).sum()), 'channels':d[ID].nunique(),
      'videos':len(d),'unique_ids':d.video_id.nunique(),'valid':int(d.engagement.count()),
      'missing':int(d.engagement.isna().sum()),'q1_pairs':len(pairs),'q2_channels':len(c),
      'top_three_upload_share_pct':100*d.groupby(ID).size().nlargest(3).sum()/len(d),
      'over_12h':int(d.duration_sec.gt(43200).sum()),'below_100_views':int(d.views.lt(100).sum()),
      'q2_diagnostics':diagnostic}
    (RES/'summary.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n',encoding='utf8')
    return pairs,cuts,bins,c
