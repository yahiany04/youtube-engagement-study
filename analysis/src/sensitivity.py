"""Exploratory alternatives using matched observations. No changes to primary results."""
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from .prepare import DATA, RES, ID, WEEKS, save, require
from .figures import new, finish, TEAL, RUST, INK, GRID

def rates(v):
    scale = 100 / v.views
    return {'standard': (v.likes + v.comments)*scale,
            'double': (v.likes + 2*v.comments)*scale,
            'likes': v.likes*scale, 'comments': v.comments*scale}

def gaps(v, seconds, stat):
    cells = v.groupby([ID, v.duration_sec.le(seconds)])['score'].agg(['count',stat]).unstack()
    cells = cells.loc[cells['count'].fillna(0).min(axis=1)>=5, stat]
    return cells[True] - cells[False]

def sensitivity():
    contrasts, freq, checks, totals, flags = [], [], [], [], []
    for name,file in [('original',DATA/'videos_clean.csv'),('followup',DATA/'replication_videos.csv')]:
        d = pd.read_csv(file, keep_default_na=False, na_values={'likes':[''],'comments':[''],'engagement_pct':['']})
        if 'eligible' in d:
            d = d.loc[d.eligible].copy()
        d['score'] = d.engagement_pct
        valid = d.dropna(subset=['likes','comments']).copy()
        require(len(valid)==d.score.count(),'Different rate denominators')
        n = d.groupby(ID).size()
        missing = d.loc[d.score.isna(),ID]
        top = missing.value_counts().idxmax()
        suspect = d.likes > d.views
        flags.append(d.loc[suspect,['video_id',ID,'views','likes','comments','score']].assign(
            sample=name,reason='likes exceed views',action='retain, then mask rate in sensitivity check'))
        totals.append(dict(sample=name,all_videos=len(d),complete=len(valid),likes=int(valid.likes.sum()),
            comments=int(valid.comments.sum()),like_share=100*valid.likes.sum()/(valid.likes.sum()+valid.comments.sum()),
            missing_likes_only=(d.likes.isna()&d.comments.notna()).sum(),
            missing_comments_only=(d.comments.isna()&d.likes.notna()).sum(),
            missing_both=(d.likes.isna()&d.comments.isna()).sum(),
            affected_channels=missing.nunique(),top_channel=d.loc[d[ID]==top,'channel_name'].iloc[0].strip(),
            top_missing=(missing==top).sum(),flags=suspect.sum()))
        for metric,y in rates(valid).items():
            valid['score']=y
            for stat in ['median','mean']:
                channel = valid.groupby(ID).score.agg(stat)
                weekly = n.loc[channel.index]/WEEKS
                rho = spearmanr(weekly,channel).statistic
                freq.append(dict(sample=name,metric=metric,stat=stat,channels=len(channel),rho=rho))
                for seconds in ([60,180,300,600] if name=='original' else [60,300]):
                    diff = gaps(valid,seconds,stat)
                    contrasts.append(dict(sample=name,metric=metric,stat=stat,seconds=seconds,
                        pairs=len(diff),higher=(diff>0).sum(),lower=(diff<0).sum(),ties=(diff==0).sum(),
                        gap=diff.median(),mean_gap=diff.mean()))
        scenarios=[('primary',d),('complete_channels',d[~d[ID].isin(missing)]),('omit_top_missing',d[d[ID]!=top])]
        if suspect.any():
            scenarios.append(('mask_flags',d.assign(score=d.score.mask(suspect))))
        for rule,v in scenarios:
            g = v.groupby(ID).score.agg(['size','mean']).dropna()
            mins = v.duration_sec.le(300)
            r=dict(sample=name,rule=rule,videos=len(v),unavailable=v.score.isna().sum(),channels=len(g),
                   rho=spearmanr(g['size']/WEEKS,g['mean']).statistic)
            for side,mask in [('short',mins),('long',~mins)]:
                r[side+'_missing']=int(v.loc[mask,'score'].isna().sum())
                r[side+'_total']=int(mask.sum())
                r[side+'_pct']=100*r[side+'_missing']/r[side+'_total']
            for k in (1,5):
                dif=gaps(v,k*60,'median')
                r['pairs_'+str(k)]=len(dif)
                r['gap_'+str(k)]=dif.median()
            checks.append(r)
    save(pd.DataFrame(contrasts),'measure_duration')
    save(pd.DataFrame(freq),'measure_frequency')
    save(pd.DataFrame(totals),'interaction_audit')
    save(pd.DataFrame(checks),'quality_checks')
    save(pd.concat(flags,ignore_index=True),'rate_flags')
    plot_checks(pd.DataFrame(contrasts),pd.DataFrame(checks))

def plot_checks(duration,quality):
    f,a=new(3.05)
    a.grid(False)
    a.grid(axis='x',color=GRID)
    a.axvline(0,color=INK,lw=1)
    options=[('standard','median'),('standard','mean'),('double','median'),('likes','median'),('comments','median')]
    for i,(sample,color,marker) in enumerate([('original',TEAL,'o'),('followup',RUST,'D')]):
        z=duration[(duration['sample']==sample)&(duration.seconds==300)].set_index(['metric','stat'])
        xs=[z.at[k,'gap'] for k in options]
        ys=np.arange(5)[::-1]+(.15 if not i else -.15)
        a.scatter(xs,ys,color=color,marker=marker,s=44,label=['Original','Follow-up'][i])
        for x,y in zip(xs,ys):
            a.text(x+.015,y,f'{x:+.3f}',color=color,va='center',fontsize=10)
    a.set_yticks(range(4,-1,-1),['Standard · median','Standard · mean','Comments ×2 · median','Likes · median','Comments · median'])
    a.set(xlim=(-.12,.65),ylim=(-.5,4.5),xlabel='Shorter minus longer per 100 views  ·  five-minute cutoff')
    a.legend(loc='lower center',bbox_to_anchor=(.5,1),ncols=2,frameon=False)
    finish(f,'09_measure_choices')
    f,a=new(2.95)
    a.grid(False)
    a.grid(axis='x',color=GRID)
    part=quality[quality.rule.isin(['primary','omit_top_missing'])]
    for i,(key,color,label) in enumerate([('short_pct',TEAL,'Up to 5 minutes'),('long_pct',RUST,'Over 5 minutes')]):
        xs=part[key].to_numpy()
        ys=np.arange(4)[::-1]+(.18 if not i else -.18)
        a.barh(ys,xs,height=.31,color=color,label=label)
        for x,y in zip(xs,ys):
            a.text(x+.09,y,f'{x:.2f}%',va='center',fontsize=10)
    a.set_yticks(range(3,-1,-1),['Original','Excluding Night TV','Follow-up','Excluding Learn English'])
    a.set(xlim=(0,9.1),ylim=(-.5,3.5),xlabel='Uploads missing likes or comments (%)')
    a.legend(loc='lower center',bbox_to_anchor=(.5,1),ncols=2,frameon=False)
    finish(f,'10_missing_channels')
