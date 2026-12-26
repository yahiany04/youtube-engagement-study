"""Select cases on coverage only, then describe the outcomes. One per draw."""
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from .prepare import ID,RES,START,save,require
from .figures import new,finish,TEAL,RUST,GRID,INK
from .periods import load_sample, SAMPLES
def profiles():
    panels=[];bins=[]
    for i,(sample,file) in enumerate(SAMPLES):
        d=load_sample(file)
        block=(pd.to_datetime(d.published_at,utc=True)-START).dt.days//28
        w=d.loc[block<6].copy()
        w['block']=block.loc[w.index]
        g=w.groupby([ID,'block']).agg(uploads=('video_id','size'),valid=('engagement_pct','count'),
                                     rate=('engagement_pct','mean'),name=('channel_name','first'))
        n=g.uploads.unstack().fillna(0)
        ok=(n==g.valid.unstack()).all(axis=1)&(n.min(axis=1)>=3)
        for k in (0,2,4):ok&=n[k].ne(n[k+1])
        ranks=n.loc[ok].min(axis=1).sort_index().sort_values(ascending=False,kind='stable')
        case=ranks.index[0]
        panel=g.loc[case].reset_index()
        panel['sample']=sample
        panel['candidate_count']=len(ranks)
        panel[ID]=case
        panel['start']=(START+pd.to_timedelta(panel.block*28,unit='D')).dt.date
        panel['end']=(START+pd.to_timedelta(panel.block*28+27,unit='D')).dt.date
        panel['busier']=panel.uploads>panel.uploads.groupby(panel.block//2).transform('min')
        panels.append(panel)
        f,axes=plt.subplots(2,1,figsize=(8.5,4.45),layout='constrained',sharex=True)
        for ax,field,lab in zip(axes,['uploads','rate'],['Uploads','Mean rate (%)']):
            ax.set_axisbelow(True)
            color=[TEAL if v else '#93ABB9' for v in panel.busier]
            x=[0,1,2.45,3.45,4.9,5.9]
            ax.bar(x,panel[field],color=color,width=.76)
            ax.set_ylim(0,panel[field].max()*1.32)
            ax.set_ylabel(lab)
            ax.grid(axis='y',color=GRID)
            for j,val in enumerate(panel[field]):
                ax.text(x[j],val+panel[field].max()*.048,f'{val:,}' if field=='uploads' else f'{val:.2f}%',ha='center',weight='bold')
        axes[-1].set_xticks(x,[k.strftime('%d %b').lstrip('0') for k in panel.start])
        axes[-1].set_xlabel('Start of each 28-day period   /   teal marks the busier period in each pair')
        finish(f,['13_case_original','14_case_followup'][i])
        c=pd.read_csv(RES/('replication_channels.csv' if i else 'channels.csv'))
        c=c[(c.uploads>=10)&(c.valid>0)].copy()
        c['band']=pd.cut(c.per_week,[0,1,3,7,np.inf],right=False,labels=['<1','1 to <3','3 to <7','7 or more'])
        b=c.groupby('band',observed=True).mean_pct.agg(['size','median']).reset_index()
        bins.append(b.assign(sample=sample))
    save(pd.concat(panels),'case_periods')
    save(pd.concat(bins),'frequency_bands')
    f,a=new(3.4)
    for i,b in enumerate(bins):
        x=np.arange(4)+(.19 if i else -.19)
        a.bar(x,b['median'],width=.36,color=[TEAL,RUST][i],label=['Original','Follow-up'][i])
        for xx,r in zip(x,b.itertuples()):
            a.text(xx,r.median+.07,f'n={r.size}',ha='center',weight='bold',fontsize=10)
    a.set_xticks(range(4),bins[0].band.tolist())
    a.set(xlabel='Eligible uploads per week',ylabel='Median of channel means (%)',ylim=(0,max(b['median'].max() for b in bins)*1.18))
    a.legend(loc='lower center',bbox_to_anchor=(.5,1),ncols=2,frameon=False)
    finish(f,'15_frequency_bands')
    f,a=new(2.6)
    a.grid(False);a.grid(axis='x',color=GRID);a.axvline(0,color=INK,lw=1)
    for i,r in enumerate(pd.read_csv(RES/'adjusted_frequency.csv').itertuples()):
        a.errorbar(r.estimate,1-i,xerr=[[r.estimate-r.low],[r.high-r.estimate]],fmt='o',color=[TEAL,RUST][i],lw=2,capsize=5,ms=8)
        a.text(r.estimate,1-i+.13,f'{r.estimate:+.3f}',ha='center',weight='bold')
    a.set_yticks([1,0],['Original','Follow-up'])
    a.set(ylim=(-.4,1.55),xlabel='Adjusted difference per doubling of uploads (percentage points)')
    finish(f,'16_adjusted_frequency')
