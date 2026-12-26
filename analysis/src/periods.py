"""Exploratory matched 28-day blocks and adjusted regression for Q2."""
from collections import defaultdict
from datetime import date
import statistics as st
import csv
import numpy as np
import pandas as pd
from scipy.stats import binomtest
import statsmodels.formula.api as smf
from .prepare import START,DATA,RES,ID,save,require
from .analysis import channel_table
from .figures import new,finish,TEAL,RUST,INK,GRID

SAMPLES=[('original','videos_clean'),('followup','replication_videos')]
RULES=[(0,3),(0,5),(8,3)]
def load_sample(file):
    d=pd.read_csv(DATA/(file+'.csv'),keep_default_na=False,na_values={'engagement':[''],'engagement_pct':[''],'likes':[''],'comments':['']})
    return d.loc[d.eligible].copy() if 'eligible' in d else d

def matched(d,offset,minimum,median=False):
    days=(pd.to_datetime(d.published_at,utc=True)-START).dt.days-offset
    g=d.assign(block=days//28).loc[days.between(0,167)].groupby([ID,'block']).engagement_pct.agg(['size','count','median' if median else 'mean']).rename(columns={'median':'mean'}).reset_index()
    g['pair']=g.block//2
    h=g[g['count']>=minimum]
    z=h[h.block%2==0].merge(h[h.block%2==1],on=[ID,'pair'],suffixes=('_a','_b'),validate='1:1')
    z=z[z.size_a!=z.size_b].copy()
    z['busier_first']=z.size_a>z.size_b
    z['gap']=np.where(z.busier_first,1,-1)*(z.mean_a-z.mean_b)
    return z

def adjusted(c):
    from statsmodels.stats.outliers_influence import variance_inflation_factor
    formula='mean_pct ~ doublings + gap_cv + log_subs + short_share + C(category) + C(language)'
    fit=smf.ols(formula,c).fit(cov_type='HC3')
    X=fit.model.exog
    y=fit.model.endog
    k=fit.model.exog_names.index('doublings')
    # Direct least squares and HC3 sandwich cross-check.
    inv=np.linalg.inv(X.T@X)
    beta=inv@X.T@y
    h=np.einsum('ij,ji->i',X,inv@X.T)
    adjusted_residuals=(y-X@beta)/(1-h)
    se=np.sqrt(np.sum(((inv@X.T)[k]*adjusted_residuals)**2))
    require(np.allclose(fit.params,beta) and np.isclose(fit.bse.iloc[k],se),'Independent OLS calculation')
    lo,hi=fit.conf_int().loc['doublings']
    inf=fit.get_influence()
    vifs=[variance_inflation_factor(X,i) for i in range(1,X.shape[1])]
    return dict(n=len(c),estimate=beta[k],low=lo,high=hi,p=fit.pvalues['doublings'],
                max_vif=max(vifs),frequency_vif=vifs[k-1],resid_median=np.median(fit.resid),
                resid_q1=np.quantile(fit.resid,.25),resid_q3=np.quantile(fit.resid,.75),
                cook_flags=int(sum(inf.cooks_distance[0]>4/len(c))),
                min_without=inf.params_not_obsi[:,k].min(),max_without=inf.params_not_obsi[:,k].max())
def study_periods():
    checks=[];models=[];pairs=[];effects=[];comparisons=[]
    extra=[]
    for idx,(sample,file) in enumerate(SAMPLES):
        d=load_sample(file)
        c=channel_table(d)
        c=c[c.valid>0]
        models.append(dict(sample=sample,**adjusted(c)))
        # Check sensitivity to extreme measurements and to the choice of summary.
        for method,frame in [('median',d),('withhold_flags',d.assign(engagement_pct=d.engagement_pct.mask(d.likes>d.views)))]:
            for offset,m in RULES:
                z=matched(frame,offset,m,method=='median')
                by_channel=z.groupby(ID).gap.agg('median' if method=='median' else 'mean')
                extra.append(dict(sample=sample,method=method,offset=offset,minimum=m,channels=len(by_channel),pairs=len(z),
                gap=by_channel.median() if method=='median' else by_channel.mean()))
        rng=np.random.default_rng(414+idx)
        for offset,m in RULES:
            z=matched(d,offset,m)
            v=z.groupby(ID).gap.mean()
            lo,hi=np.percentile(np.mean(rng.choice(v.to_numpy(),(10000,len(v))),axis=1),[2.5,97.5])
            pos,neg=int((v>0).sum()),int((v<0).sum())
            checks.append(dict(sample=sample,offset=offset,minimum=m,pairs=len(z),channels=len(v),
                higher=pos,lower=neg,ties=len(v)-pos-neg,gap=v.mean(),low=lo,high=hi,
                sign_p=binomtest(pos,pos+neg).pvalue,busier_first=z.busier_first.sum(),
                earlier_gap=z.loc[z.busier_first,'gap'].mean(),later_gap=z.loc[~z.busier_first,'gap'].mean()))
            pairs.append(z.assign(sample=sample,offset=offset,minimum=m))
            effects.append(v.rename('gap').reset_index().assign(sample=sample,offset=offset,minimum=m))
    save(pd.DataFrame(extra),'period_sensitivity')
    save(pd.DataFrame(models),'adjusted_frequency')
    from statsmodels.stats.multitest import multipletests
    adj=multipletests([r['sign_p'] for r in checks],method='holm')[1]
    for row,a in zip(checks,adj):row['holm_p']=a
    save(pd.DataFrame(checks),'period_checks')
    save(pd.concat(pairs),'period_pairs')
    save(pd.concat(effects),'period_channels')
    period_charts(pd.DataFrame(checks),pd.concat(effects))
    from .profiles import profiles
    profiles()
def period_charts(checks,effects):
    f,a=new(3.5)
    a.grid(False);a.grid(axis='x',color=GRID)
    a.axvline(0,color=INK,lw=1)
    for i,(sample,color,label,marker) in enumerate([('original',TEAL,'Original','o'),('followup',RUST,'Follow-up','D')]):
        g=checks[checks['sample']==sample]
        y=np.arange(3)[::-1]+(.14 if not i else -.14)
        a.errorbar(g.gap,y,xerr=[g.gap-g.low,g.high-g.gap],fmt=marker,color=color,capsize=4,lw=2,label=label)
    a.set_yticks([2,1,0],['At least 3 rates','At least 5 rates','Start 8 days later'])
    a.set(ylim=(-.5,2.5),xlabel='Busier minus quieter engagement (percentage points)')
    a.legend(loc='lower center',bbox_to_anchor=(.5,1),ncols=2,frameon=False)
    finish(f,'11_period_checks')
    f,a=new(3.3)
    a.grid(False)
    a.axvline(0,color=INK,lw=1)
    rng=np.random.default_rng(42)
    for i,(s,col) in enumerate([('original',TEAL),('followup',RUST)]):
        obs=effects[(effects['sample']==s)&(effects.minimum==3)&(effects.offset==0)].gap
        a.scatter(obs,1-i+rng.uniform(-.21,.21,len(obs)),alpha=.72,s=24,color=col,edgecolor='white',lw=.3)
        a.vlines(obs.mean(),1-i-.27,1-i+.27,color=col,lw=3)
        a.text(.02,.93-.49*i,f'{len(obs)} channels   /   {int((obs>0).sum())} higher in busier periods',transform=a.transAxes,color=col,weight='bold')
    a.set_yticks([1,0],['Original','Follow-up'])
    a.set(ylim=(-.5,1.5),xlabel='Within-channel change in percentage points')
    finish(f,'12_period_spread')

def verify_periods():
    """Use day arithmetic and raw counts, independent of the pandas pairing code."""
    from .validate import read,near
    rows=read(RES/'period_checks.csv')
    require(len(rows)==6,'Missing schedule checks')
    for sample,file in SAMPLES:
        videos=[v for v in read(DATA/(file+'.csv')) if v.get('eligible','True')=='True']
        for r in (k for k in rows if k['sample']==sample):
            m=int(r['minimum']);off=int(r['offset'])
            groups=defaultdict(lambda:defaultdict(list))
            flagged=defaultdict(lambda:defaultdict(list))
            for a in videos:
                day=(date.fromisoformat(a['published_at'][:10])-date(2026,6,1)).days-off
                if 0<=day<168:
                    val=None if '' in [a['likes'],a['comments']] else (float(a['likes'])+float(a['comments']))/int(a['views'])*100
                    groups[a[ID]][day//28].append(val)
                    flagged[a[ID]][day//28].append(None if float(a['likes'] or 0)>int(a['views']) else val)
            all_diffs={};count=0
            for k,blocks in groups.items():
                diff=[]
                for j in (0,2,4):
                    x,y=sorted([blocks[j],blocks[j+1]],key=len)
                    if len(x)==len(y):continue
                    x,y=([v for v in obs if v is not None] for obs in (x,y))
                    if min(len(x),len(y))>=m:diff.append(st.mean(y)-st.mean(x))
                if diff:all_diffs[k]=st.mean(diff)
                count+=len(diff)
            near(count,r['pairs']);near(len(all_diffs),r['channels'])
            near(st.mean(all_diffs.values()),r['gap'])
            near(sum(x>0 for x in all_diffs.values()),r['higher'])
            saved={v[ID]:v['gap'] for v in read(RES/'period_channels.csv') if v['sample']==sample and int(v['offset'])==off and int(v['minimum'])==m}
            require(set(saved)==set(all_diffs),'Schedule IDs')
            for k in saved:near(all_diffs[k],saved[k])
            for alt in read(RES/'period_sensitivity.csv'):
                if alt['sample']!=sample or int(alt['offset'])!=off or int(alt['minimum'])!=m:continue
                op=st.median if alt['method']=='median' else st.mean
                by=[]
                for blocks in (groups if op==st.median else flagged).values():
                    differences=[]
                    for j in (0,2,4):
                        x,y=sorted([blocks[j],blocks[j+1]],key=len)
                        if len(x)==len(y):continue
                        x,y=([v for v in a if v is not None] for a in (x,y))
                        if min(len(x),len(y))>=m:differences.append(op(y)-op(x))
                    if differences:by.append(op(differences))
                near(len(by),alt['channels']);near(op(by),alt['gap'])
    print('PASS: matched periods, direction counts and every within-channel difference.')

